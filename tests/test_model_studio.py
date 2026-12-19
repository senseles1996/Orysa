"""Live profile settings may change only through their owner's session."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from test_app import Client, social_app
import model_studio


class ProfileModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.folder.name)/"test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        cls.port = cls.server.server_port
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def account(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username, "date_of_birth":"1990-03-12",
            "password":"testing-orysa-local", "rules_accepted":"1"})
        self.assertEqual(status,303,body)
        return client

    def test_visibility_and_conflicts(self):
        owner = self.account("portrait_owner")
        other = self.account("portrait_other")
        visitor = Client(self.port)
        path = "/profile/portrait_owner"
        config = dict(model_studio.DEFAULT, active=1, model=4, hair=2, angle=-51)
        payload = {"settings":config, "revision":0}
        self.assertEqual(visitor.post_json("/model/save",payload)[0],401)
        self.assertEqual(owner.post_json("/model/save",payload,csrf=False)[0],403)
        self.assertEqual(owner.post_json("/model/save",payload)[0],200)
        self.assertEqual(owner.post_json("/model/save",payload)[0],409)
        self.assertIn('&quot;angle&quot;: -51',visitor.request("GET",path)[2])
        self.assertNotIn('&quot;angle&quot;: -51',other.request("GET","/model")[2])
        with social_app.connect(self.db) as conn:
            conn.execute("UPDATE users SET is_private=1 WHERE username='portrait_owner'")
            conn.commit()
        for client in (visitor,other):
            self.assertNotIn("data-portrait",client.request("GET",path)[2])
        self.assertIn('&quot;angle&quot;: -51',owner.request("GET",path)[2])
        self.assertEqual(owner.post_json("/model/save",{
            "revision":1,"settings":dict(config,active=0)})[0],200)
        html=owner.request("GET",path)[2]
        self.assertIn('data-portrait=""',html)
        self.assertIn('&quot;angle&quot;: -51',html.split('data-studio="',1)[1].split('"',1)[0])
        with social_app.connect(self.db) as conn:
            conn.execute("UPDATE users SET is_private=0 WHERE username='portrait_owner'")
            conn.commit()
        for client in (visitor,other):
            html=client.request("GET",path)[2]
            self.assertNotIn('data-studio="',html)
            self.assertNotIn('&quot;angle&quot;: -51',html)

    def test_motion_settings_and_visibility(self):
        owner = self.account("motion_owner")
        visitor = Client(self.port)
        path = "/profile/motion_owner"
        valid = [0,-100,20,100]*24
        draft = dict(model_studio.DEFAULT,active=1,motion=5)
        def post(settings,revision=0):
            return owner.post_json("/model/save",{"settings":settings,"revision":revision})[0]
        self.assertEqual(post(draft),400)
        self.assertEqual(post(dict(draft,motion=3,gesture=valid)),400)
        for clip in [valid[:-1], valid+[0], '0'*96, None, *([v]+valid[1:] for v in
                     [101,-101,0.0,True,"0",None,[0]])]:
            with self.subTest(clip=str(clip)[:12]):
                self.assertEqual(post(dict(draft,gesture=clip)),400)
        config = dict(draft,gesture=valid)
        self.assertEqual(post(config),200)
        self.assertEqual(post(config),409)
        html=visitor.request("GET",path)[2]
        self.assertIn('&quot;gesture&quot;: [0, -100, 20, 100',html)
        self.assertNotIn('data-studio="',html)
        with social_app.connect(self.db) as conn:
            conn.execute("UPDATE users SET is_private=1 WHERE username='motion_owner'")
            conn.commit()
        self.assertNotIn('&quot;gesture&quot;',visitor.request("GET",path)[2])
        self.assertEqual(post(dict(draft,motion=0),1),200)
        self.assertNotIn('&quot;gesture&quot;',owner.request("GET",path)[2])

    def test_scan_is_eligible_owner_only(self):
        owner = self.account("studio_scan")
        guest = Client(self.port)
        page = "/profile/studio_scan"
        self.assertIn('data-scan="',owner.request("GET",page)[2])
        self.assertNotIn('data-scan="',guest.request("GET",page)[2])
        with social_app.connect(self.db) as conn:
            conn.execute("UPDATE users SET age_band='16-17' WHERE username='studio_scan'")
            conn.commit()
        self.assertIn('data-scan=""',owner.request("GET",page)[2])
        for extras in (dict(features=[1]*8),dict(motion=5,gesture=[0]*96,emotes=[1]*144)):
            draft = dict(model_studio.DEFAULT, **extras)
            self.assertEqual(owner.post_json("/model/save",{"settings":draft,"revision":0})[0],403)

    def test_scan_profiles_and_deep_links(self):
        user=self.account("studio_models")
        for revision,number in enumerate(range(8,13)):
            draft=dict(model_studio.DEFAULT,model=number,active=1)
            self.assertEqual(user.post_json("/model/save",{"settings":draft,"revision":revision})[0],200)
            self.assertIn(f'&quot;model&quot;: {number}', user.request("GET","/model")[2])
            self.assertEqual(user.request("GET",f"/me?tab=studio&look={number}")[0],303)

    def test_untrusted_input(self):
        user = self.account("portrait_input")
        for key,value in (("file","bad"),("angle",181),("active",True),
                          ("model","1"),("jaw",-11),("model",13),("hair",1.5)):
            settings=dict(model_studio.DEFAULT, **{key:value})
            self.assertEqual(user.post_json("/model/save",{"settings":settings,"revision":0})[0],400)

    def test_navigation_rule_precedes_external_css_with_exact_hash(self):
        import base64
        import hashlib
        guest = Client(self.port)
        rule = "@view-transition{navigation:auto}"
        digest = base64.b64encode(hashlib.sha256(rule.encode()).digest()).decode()
        for path in ("/shop", "/marketplace", "/model", "/shop/runway"):
            status, headers, html = guest.request("GET",path)
            self.assertEqual(status,200)
            csp = headers["content-security-policy"][0]
            self.assertIn(f"'sha256-{digest}'",csp)
            self.assertNotIn("'unsafe-inline'",csp)
            self.assertLess(html.index(f"<style>{rule}</style>"),html.index('rel="stylesheet"'))

    def test_group_photos_require_login_in_feed_and_profile(self):
        import base64
        author = self.account("look_group")
        guest = Client(self.port)
        self.assertEqual(author.post_json("/groups", {"name":"Look studio","slug":"looks"})[0],201)
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        status, _, raw = author.post_multipart("/posts", fields={
            "group_slug":"looks", "body":"Look of the day"}, file_field="image", file_bytes=png)
        self.assertEqual(status,201,raw)
        photo = json.loads(raw)["image_url"]
        self.assertEqual(guest.request("GET",photo)[0],404)
        for path in ("/", "/profile/look_group", "/groups/looks"):
            html = guest.request("GET",path)[2]
            self.assertIn("Look of the day",html)
            self.assertIn("group-media-login",html)
            self.assertNotIn(photo,html)
            self.assertIn(photo,author.request("GET",path)[2])

    def test_first_model_tone_uses_only_explicitly_worn_coat(self):
        owner = self.account("portrait_coat")
        def tone(value):
            self.assertIn(f'&quot;tone&quot;: {value}', owner.request("GET", "/model")[2])
        self.assertEqual(owner.post_json("/world/choice", {"item":"coat","value":2})[0], 200)
        tone(0)
        self.assertEqual(owner.post_json("/avatar/save", {"avatar":{"top":"sofia_trench"}})[0], 200)
        tone(4)
        settings = dict(model_studio.DEFAULT, active=1, tone=5)
        self.assertEqual(owner.post_json("/model/save", {"settings":settings,"revision":0})[0], 200)
        tone(5)

    def test_coats_are_wearable_and_free(self):
        user = self.account("coat_owner")
        shop=user.request("GET","/shop")[2]
        for key,_,_,color in model_studio.COATS:
            self.assertIn(f'data-piece="{key}"',shop)
            status,_,body=user.post_json("/avatar/save", {"avatar":{"top":key,"top_color":color}})
            self.assertEqual(status,200)
            self.assertEqual(json.loads(body)["avatar"]["top"],key)
            self.assertEqual(user.post_json("/shop/buy",{"field":"top","value":key})[0],400)
        self.assertEqual(user.post_json("/avatar/save",{"avatar":{"top":"blazer"}})[0],403)
        self.assertEqual(user.post_json("/shop/buy",{"field":"car","value":"city_car"})[0],400)

class FaceSettingsTest(unittest.TestCase):
    def test_bounds_and_capture_dependencies(self):
        base = dict(model_studio.DEFAULT, features=[-10, 10]*4)
        self.assertTrue(model_studio.is_model(base))
        scan = dict(base, motion=5, emotes=[0, 100]*72, gesture=[1, -1]*48)
        self.assertTrue(model_studio.is_model(scan))
        for key, maximum, minimum in (('features',10,-10),('emotes',100,0)):
            for bad in [None, [], scan[key][1:], scan[key]+[0], *(
                    [v]+scan[key][1:] for v in [maximum+1,minimum-1,True,1.0,'1'])]:
                with self.subTest(field=key, bad=str(bad)[:10]):
                    self.assertFalse(model_studio.is_model(dict(scan, **{key:bad})))
        self.assertFalse(model_studio.is_model(dict(base, motion=5, emotes=scan['emotes'])))
        self.assertFalse(model_studio.is_model(dict(base, motion=6, emotes=scan['emotes'])))
        self.assertFalse(model_studio.is_model(dict(scan, patch='private')))
