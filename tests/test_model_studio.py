"""Live profile settings may change only through their owner's session."""
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import threading
import unittest
from test_app import Client, social_app
import model_studio


class WardrobePage(HTMLParser):
    """Read the same server-rendered metadata as the wardrobe and shop."""
    def __init__(self, html):
        super().__init__()
        self.collection = None
        self.wardrobe = None
        self.cards = {}
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id") == "world-room" and "data-collection" in attrs:
            self.collection = json.loads(attrs["data-collection"])
        if attrs.get("id") == "portrait-editor" and "data-wardrobe" in attrs:
            self.wardrobe = json.loads(attrs["data-wardrobe"])
        if "data-piece" in attrs and "item-card" in attrs.get("class", "").split():
            self.cards[attrs["data-piece"]] = attrs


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

    def setUp(self):
        # Independent cases use the same loopback IP and local HTTP server.
        self.server.rate_limiter.reset("register:127.0.0.1")

    def account(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username, "date_of_birth":"1990-03-12",
            "password":"testing-orysa-local", "rules_accepted":"1"})
        self.assertEqual(status,303,body)
        return client

    def test_standalone_wardrobe_only_exposes_owned_garments(self):
        owner = self.account("private_fitting")
        guest = Client(self.port)
        self.assertEqual(WardrobePage(guest.request("GET", "/model")[2]).wardrobe, [])
        path = "/profile/private_fitting"
        self.assertIsNone(WardrobePage(guest.request("GET", path)[2]).collection)
        for age in ("18+", "16-17"):
            with social_app.connect(self.db) as conn:
                conn.execute("UPDATE users SET age_band=? WHERE username='private_fitting'", (age,))
                conn.commit()
            items = WardrobePage(owner.request("GET", path)[2]).collection["items"]
            expected = sorted([field, key, "", True] for field, key, _, owned in items
                              if field in ("top", "bottoms", "shoes") and owned)
            self.assertTrue(expected)
            wardrobe = WardrobePage(owner.request("GET", "/model")[2]).wardrobe
            self.assertEqual(wardrobe, expected if age == "18+" else [])

    def test_visibility_and_conflicts(self):
        owner = self.account("portrait_owner")
        other = self.account("portrait_other")
        visitor = Client(self.port)
        path = "/profile/portrait_owner"
        config = dict(model_studio.DEFAULT, active=1, model=13, hair=2, angle=-51)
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

    def test_garment_save_keeps_profile_model_and_owner_controls_private(self):
        owner = self.account("closet_identity")
        guest = Client(self.port)
        path = "/profile/closet_identity"
        html = owner.request("GET", path)[2]
        self.assertIn('class="loft-choose"', html)
        self.assertNotIn('data-avatar-hero', html)
        self.assertNotIn('class="loft-choose"', guest.request("GET", path)[2])
        settings = dict(model_studio.DEFAULT, model=8, active=1)
        self.assertEqual(owner.post_json("/model/save", {"settings":settings, "revision":0})[0], 200)
        avatar = json.loads(owner.request("GET", "/api/avatar/closet_identity")[2])["avatar"]
        new_top = "shirt" if avatar["top"] != "shirt" else "tshirt"
        self.assertEqual(owner.post_json("/avatar/save", {"avatar":dict(avatar, top=new_top)})[0], 200)
        for client in (owner, guest):
            html = client.request("GET", path)[2]
            self.assertNotIn("data-avatar-hero", html)
            self.assertNotIn('class="loft-choose"', html)
            portrait = html.split('data-portrait="', 1)[1].split('"', 1)[0]
            self.assertIn('&quot;model&quot;: 15', portrait)
            collection = WardrobePage(html).collection
            if client is owner:
                self.assertEqual(collection["outfit"]["top"], new_top)
            else:
                self.assertIsNone(collection)

    def test_starter_pictures_seed_only_the_owners_private_draft(self):
        guest = Client(self.port)
        for old_key, (number, _) in social_app.STARTER_MODELS.items():
            html = guest.request("GET", "/register?starter_look=" + old_key)[2]
            self.assertNotIn("/static/starter-", html)
            options = html.split('class="starter-looks"', 1)[1].split('</fieldset>', 1)[0]
            checked = [option for option in options.split("</label>") if " checked" in option]
            self.assertEqual(len(checked), 1)
            self.assertIn(f'value="model-{number}"', checked[0])
            self.assertIn(f'/static/portrait-{number}.webp', checked[0])
            owner = Client(self.port)
            name = "starterdraft_" + old_key
            status, _, _ = owner.request("POST", "/register", data={
                "username": name, "display_name": name, "starter_look": f"model-{number}",
                "password": "testing-orysa-local", "date_of_birth": "1990-03-12", "rules_accepted": "1"})
            self.assertEqual(status, 303)
            welcome = owner.request("GET", "/welcome")[2]
            self.assertIn(f'/static/portrait-{number}.webp', welcome)
            self.assertIn('class="tour-face" href="/model#scan"', welcome)
            path = "/profile/" + name
            profile = owner.request("GET", path)[2]
            self.assertIn(f'&quot;model&quot;: {number}', profile.split('data-studio="')[1].split('"')[0])
            self.assertIn('data-revision="1"', profile)
            self.assertIn('data-portrait=""', guest.request("GET", path)[2])
            self.assertNotIn('data-studio=', guest.request("GET", path)[2])
            self.assertIn('data-studio-preview="0"', guest.request("GET", "/people?q=" + name)[2])
            draft = dict(model_studio.DEFAULT, model=number, active=1)
            self.assertEqual(owner.post_json("/model/save", {"settings":draft, "revision":1})[0], 200)
            self.assertIn(f'data-studio-preview="{number}"', guest.request("GET", "/people?q=" + name)[2])
            draft.update(features=[0]*8)
            self.assertEqual(owner.post_json("/model/save", {"settings":draft, "revision":2})[0], 200)
            self.assertIn('data-studio-preview="0"', guest.request("GET", "/people?q=" + name)[2])

    def test_studio_lists_current_and_archived_model_credits(self):
        guest = Client(self.port)
        article = guest.request("GET", "/help/3d-studio")[2]
        for filename, credit in (("portrait-AvatarSDK-LICENSE.txt", "Avatar SDK"),
                                 ("scans-LICENSE.txt", "HSRD-100")):
            self.assertIn(f'href="/static/{filename}"', article)
            status, _, license_text = guest.request("GET", "/static/" + filename)
            self.assertEqual(status, 200)
            self.assertIn(credit, license_text)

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

    def test_wardrobe_and_expression_round_trip(self):
        user = self.account("knitwear")
        for rev, actor in enumerate((15,17,16,25)):
            look = dict(model_studio.DEFAULT, active=1, model=actor, topStyle=2, bottomStyle=3,
                        shoeStyle=1, hairStyle=3, emotion=20, motion=19)
            self.assertEqual(user.post_json("/model/save", {"settings":look,"revision":rev})[0],200)
            html = user.request("GET", "/model")[2]
            for field in ("emotion", "topStyle", "bottomStyle", "shoeStyle", "hairStyle"):
                self.assertIn(f'&quot;{field}&quot;: {look[field]}', html)
            for invalid in [dict(look,model=18),dict(look,shoeStyle=3),dict(look,hairStyle=True),
                            dict(look,bottomStyle=4),dict(look,hairStyle=4),
                            dict(look,bottomStyle=1.0),dict(look,emotion=-1),dict(look,texture="img")]:
                self.assertFalse(model_studio.is_model(invalid))
        self.assertTrue(model_studio.is_model(model_studio.DEFAULT))

    def test_shared_top_styles_round_trip_on_every_actor(self):
        user = self.account("shared_closet")
        revision = 0
        for actor in model_studio.ACTIVE_MODELS:
            # Old slots remain valid; the new wardrobe has identical IDs
            # on every rig, rather than private per-character indices.
            for style in range(model_studio.MAX_TOP_STYLE + 1):
                look = dict(model_studio.DEFAULT, active=1, model=actor,
                            topStyle=style, bottomStyle=3, shoeStyle=2,
                            hairStyle=1, tone=5, lower=2, motion=19)
                with self.subTest(actor=actor, style=style):
                    self.assertEqual(user.post_json("/model/save", {
                        "settings": look, "revision": revision})[0], 200)
                    self.assertEqual(model_studio.read_settings(json.dumps(look)), look)
                    html = user.request("GET", "/model")[2]
                    self.assertIn(f'&quot;topStyle&quot;: {style}', html)
                    for invalid in (-1, 8, 3.0, True, "3", None):
                        self.assertFalse(model_studio.is_model(dict(look, topStyle=invalid)))
                revision += 1
        for retired in model_studio.PREVIOUS_MODELS:
            self.assertFalse(model_studio.is_model(dict(model_studio.DEFAULT,
                                                         model=retired, topStyle=3)))

    def test_every_expression_survives_save_and_reload(self):
        owner = self.account("expressions")
        # Cross the previous upper limit, then restore automatic expressions.
        with social_app.connect(self.db) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='expressions'").fetchone()[0]
            for revision, emotion in enumerate((*range(1, 21), 0)):
                model = model_studio.ACTIVE_MODELS[revision % len(model_studio.ACTIVE_MODELS)]
                draft = dict(model_studio.DEFAULT, active=1, model=model, motion=18, emotion=emotion)
                with self.subTest(emotion=emotion):
                    self.assertEqual(owner.post_json("/model/save", {
                        "revision": revision, "settings": draft})[0], 200)
                    self.assertEqual(model_studio.load(conn, uid), (draft, revision + 1))
            self.assertFalse(model_studio.is_model(dict(draft, emotion=21)))
            self.assertFalse(model_studio.is_model(dict(draft, emotion="20")))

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
        self.assertNotIn('/model#scan', owner.request("GET", "/welcome?preview=1")[2])
        for extras in (dict(features=[1]*8),dict(motion=5,gesture=[0]*96,emotes=[1]*144)):
            draft = dict(model_studio.DEFAULT, **extras)
            self.assertEqual(owner.post_json("/model/save",{"settings":draft,"revision":0})[0],403)

    def test_studio_materials_available(self):
        for index in range(2):
            name = f"portrait-card{index}-ao.jpg"
            status, headers, _ = Client(self.port).request("GET", "/static/" + name)
            self.assertEqual(status, 200)
            self.assertEqual(headers["content-type"], ["image/jpeg"])
            self.assertGreater(int(headers["content-length"][0]), 100000)
        status, headers, _ = Client(self.port).request("GET", "/static/portrait-still.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["content-type"][0])

    def test_scan_profiles_and_deep_links(self):
        user=self.account("studio_models")
        for local_id in (20, 21):
            previous = dict(model_studio.DEFAULT, model=local_id, motion=19, emotion=11)
            self.assertFalse(model_studio.is_model(previous))
            self.assertEqual(model_studio.read_settings(json.dumps(previous)),
                             dict(previous, model=model_studio.DENYS))
        self.assertEqual(model_studio.ACTIVE_MODELS, (15, 16, 17, 25))
        self.assertIn('&quot;model&quot;: 15', user.request("GET","/model")[2])
        for revision,number in enumerate(model_studio.ACTIVE_MODELS):
            draft=dict(model_studio.DEFAULT,model=number,active=1,upper=2,lower=3,motion=9)
            self.assertEqual(user.post_json("/model/save",{"settings":draft,"revision":revision})[0],200)
            self.assertIn(f'&quot;model&quot;: {number}', user.request("GET","/model")[2])
            status, headers, _ = user.request("GET",f"/me?tab=studio&look={number}")
            self.assertEqual(status,303)
            self.assertEqual(headers["location"],[f"/profile/studio_models?look={number}#studio"])
        for model, style, expected in [(15, "3", "&hairStyle=3"), (17, "0", "&hairStyle=0"),
                                       (16, "-1", ""), (25, "4", "")]:
            url = f"/me?tab=studio&look={model}&hairStyle={style}"
            self.assertEqual(user.request("GET", url)[1]["location"],
                             [f"/profile/studio_models?look={model}{expected}#studio"])
        self.assertEqual(user.request("GET", "/me?tab=studio&look=23&hairStyle=2")[1]["location"],
                         ["/profile/studio_models?look=15&hairStyle=2#studio"])
        for move in ("Clapping", "Talking", "Samba", "ArmWave", "RunningMan", "Charleston", "Bboy"):
            status, headers, _ = user.request("GET", f"/me?tab=studio&look=15&move={move}")
            self.assertEqual(status, 303)
            self.assertEqual(headers["location"], [f"/profile/studio_models?look=15&move={move}#studio"])
        self.assertEqual(user.request("GET", "/me?tab=studio&move=unlisted")[1]["location"],
                         ["/profile/studio_models#studio"])
        for number in model_studio.ACTIVE_MODELS:
            for mode in range(14, 24):
                self.assertTrue(model_studio.is_model(dict(model_studio.DEFAULT, model=number, motion=mode)))
        self.check_retired_portraits(user)

    def check_retired_portraits(self, user):
        guest = Client(self.port)
        with social_app.connect(self.db) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='studio_models'").fetchone()[0]
            retired = dict(enumerate((15,17,17,17,15,17,15,15,16,17,15,15,16,17), 1))
            retired.update({18:25, 19:17, 22:16, 23:15, 24:16, 26:15, 27:17})
            for old, current in retired.items():
                settings = dict(model_studio.DEFAULT, model=old, active=1, motion=5,
                                gesture=[1]*96, emotes=[2]*144, angle=29, body=-3)
                if old in (8,10,13,14):
                    settings.update(base=1, upper=2, lower=3, vest=1)
                if old >= 18:
                    settings.update(upper=2, lower=3, emotion=12)
                    scanned = dict(settings, features=[1]*8, contour=[-2]*6)
                    self.assertEqual(model_studio.read_settings(json.dumps(scanned)),
                                     dict(scanned, model=current))
                raw = json.dumps(settings)
                conn.execute("INSERT OR REPLACE INTO profile_models(user_id,settings,revision)"
                             " VALUES (?,?,7)", (uid,raw))
                conn.commit()
                self.assertEqual(model_studio.load(conn,uid), (dict(settings,model=current),7))
                self.assertIn(f'&quot;model&quot;: {current}', guest.request("GET","/profile/studio_models")[2])
                self.assertIn(f'data-studio-preview="{current}"', guest.request("GET","/people?q=studio_models")[2])
                headers = user.request("GET",f"/me?tab=studio&look={old}")[1]
                self.assertEqual(headers["location"],[f"/profile/studio_models?look={current}#studio"])
                self.assertEqual(conn.execute("SELECT settings FROM profile_models WHERE user_id=?",
                                              (uid,)).fetchone()[0], raw)
                # Previously open tabs can still save, while older retired IDs stay read-only.
                compatible = old in (8,9,10,13,14)
                response = user.post_json("/model/save",{"settings":settings,"revision":7})
                self.assertEqual(response[0], 200 if compatible else 400)
                self.assertEqual(model_studio.load(conn,uid), (dict(settings,model=current),8 if compatible else 7))

    def test_untrusted_input(self):
        user = self.account("portrait_input")
        for key,value in (("file","bad"),("angle",181),("active",True),
                          ("model","1"),("jaw",-11),("model",28),("emotion",21),("emotion",True),("emotion",4.5),("topStyle",8),("hairStyle",-1),("motion",24),("model",[]),("model",15.0),("hair",1.5)):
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
        for path in ("/?feed=all", "/profile/look_group", "/groups/looks"):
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

    def test_wardrobe_redirects_preserve_only_matching_runway_variants(self):
        owner = self.account("wardrobe_links")
        guest = Client(self.port)
        cases = [
            ("", "#wardrobe"),
            ("&piece=sofia_trench", "#piece=sofia_trench"),
            ("&piece=jacket&runway=6", "#piece=jacket&runway=6"),
            ("&piece=jacket&runway=1", "#piece=jacket"),
            ("&piece=boots&runway=9", "#piece=boots"),
            ("&piece=boots%26runway%3D2", "#wardrobe"),
            ("&runway=5", "#outfit=5"),
            ("&runway=0", "#wardrobe"),
        ]
        for client, base in ((owner, "/profile/wardrobe_links"), (guest, "/login")):
            for query, fragment in cases:
                with self.subTest(base=base, query=query):
                    status, headers, _ = client.request("GET", "/me?tab=wardrobe" + query)
                    self.assertEqual(status, 303)
                    self.assertEqual(headers["location"], [base + fragment])

    def test_wardrobe_owner_and_catalogue_share_prices_and_dyes(self):
        owner = self.account("wardrobe_owner")
        path = "/profile/wardrobe_owner"
        for visitor in (Client(self.port), self.account("wardrobe_other")):
            status, _, html = visitor.request("GET", path)
            self.assertEqual(status, 200)
            self.assertIsNone(WardrobePage(html).collection)
        closet = WardrobePage(owner.request("GET", path)[2]).collection
        self.assertEqual(closet["handle"], "wardrobe_owner")
        self.assertTrue(closet["canPurchase"])
        self.assertEqual(len(closet["lookNames"]), len(closet["looks"]))
        self.assertEqual(closet["looks"][0]["top"], "sweater")
        self.assertEqual(closet["colors"]["sweater"], "#771e32")
        self.assertEqual(closet["looks"][0]["top_color"], "#22252a")
        cards = WardrobePage(owner.request("GET", "/shop")[2]).cards
        inventory = {(slot, key): owned for slot, key, _, owned in closet["items"]}
        for key, _, _, color in model_studio.COATS:
            self.assertTrue(inventory["top", key])
            self.assertEqual(closet["colors"][key], color)
        dyes = {"top": "top_color", "bottoms": "bottom_color", "shoes": "shoe_color"}
        self.assertLessEqual({key for slot, key in inventory if slot in dyes}, cards.keys())
        for key, card in cards.items():
            with self.subTest(piece=key):
                slot = card["data-slot"]
                self.assertEqual(int(card["data-owned"]), inventory[slot, key])
                self.assertEqual(int(card["data-price"]), closet["prices"][key])
                if slot not in dyes:
                    continue
                dye = dyes[slot]
                self.assertIn(closet["colors"][key], dict(social_app.AVATAR_OPTIONS[dye]))
                variants = [(str(i), look[dye]) for i, look in enumerate(closet["looks"], 1)
                            if look[slot] == key]
                self.assertEqual(card["data-looks"], ",".join(i for i, _ in variants))
                self.assertEqual(card["data-colors"], ",".join(color for _, color in variants))

    def funded_account(self, username, balance):
        owner = self.account(username)
        with social_app.connect(self.db) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()[0]
            conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) VALUES (?,?)", (uid, balance))
            conn.commit()
        return owner

    def test_same_catalogue_across_models_with_separate_ownership_and_fits(self):
        owner = self.funded_account("atelier_own", 1000)
        peer = self.account("atelier_peer")
        for client, actor in ((owner, 15), (peer, 17)):
            settings = dict(model_studio.DEFAULT, model=actor, active=1)
            self.assertEqual(client.post_json("/model/save", {"settings": settings, "revision": 0})[0], 200)

        def closet(client, name):
            return WardrobePage(client.request("GET", "/profile/" + name)[2]).collection

        before = closet(owner, "atelier_own")
        order = dict(field="top", value="jacket", total=before["prices"]["jacket"], idem="atelier-jacket")
        self.assertEqual(owner.post_json("/shop/buy", order)[0], 200)
        self.assertEqual(closet(owner, "atelier_own")["outfit"], before["outfit"])
        self.assertEqual(owner.post_json("/avatar/save", {"avatar": {"top": "jacket"}})[0], 200)
        self.assertEqual(peer.post_json("/avatar/save", {"avatar": {"top": "jacket"}})[0], 403)
        first, second = closet(owner, "atelier_own"), closet(peer, "atelier_peer")
        self.assertNotEqual(first["outfit"]["top"], second["outfit"]["top"])
        self.assertEqual(first["atelier"], second["atelier"])
        self.assertEqual(first["atelier"], before["atelier"])
        self.assertEqual([preset["name"] for preset in first["atelier"]], ["Graphite", "Sage", "Cherry"])
        self.assertEqual([row[:3] for row in first["items"]], [row[:3] for row in second["items"]])
        self.assertEqual(first["prices"], second["prices"])
        self.assertIsNone(closet(peer, "atelier_own"))
        for client, owned in ((owner, "1"), (peer, "0"), (Client(self.port), "0")):
            cards = WardrobePage(client.request("GET", "/shop")[2]).cards
            # The two reset options are wardrobe controls, not shop products.
            self.assertEqual(set(cards), {key for _, key, _, _ in first["items"] if key not in ("none", "bald")})
            self.assertEqual(cards["jacket"]["data-owned"], owned)
            self.assertEqual(cards["jacket"]["data-worn"], owned)
            for look in first["atelier"]:
                members = {key for key, card in cards.items() if look["name"] in card["data-atelier"]}
                self.assertEqual(members, {look["fit"][slot] for slot in ("top", "bottoms", "shoes")})

    def test_catalogue_form_returns_to_look_and_charges_only_missing_items(self):
        owner = self.funded_account("wardrobe_outfit", 1000)
        path = "/profile/wardrobe_outfit"
        closet = WardrobePage(owner.request("GET", path)[2]).collection
        look = closet["looks"][3]
        form = dict(field="top", value=look["top"], total=closet["prices"][look["top"]],
                    csrf_token=owner.csrf(), idem="wardrobe-jacket-004")
        for number, destination in (("4", "/shop?piece=jacket&look=4"),
                                    ("1", "/shop?piece=jacket")):
            status, headers, _ = owner.request("POST", "/shop/buy", data=dict(form, runway=number))
            self.assertEqual(status, 303)
            self.assertEqual(headers["location"], [destination])
        missing = [look["bottoms"], look["shoes"]]
        total = sum(closet["prices"][key] for key in missing)
        order = dict(items=missing, total=total, idem="wardrobe-complete-004")
        status, _, body = owner.post_json("/shop/checkout", order)
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["balance"], 1000 - form["total"] - total)
        updated = WardrobePage(owner.request("GET", path)[2]).collection
        owned = {key for _, key, _, have in updated["items"] if have}
        self.assertLessEqual({look["top"], *missing}, owned)
        before = json.loads(owner.request("GET", "/api/avatar/wardrobe_outfit")[2])["avatar"]
        self.assertNotEqual(before["top"], look["top"])
        outfit = {**before, **look}
        status, _, body = owner.post_json("/avatar/save", {"previous": before, "avatar": outfit})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["avatar"], outfit)

    def test_purchase_is_not_wear_and_stale_edits_do_not_overwrite(self):
        owner = self.funded_account("wardrobe_buyer", 500)

        def avatar():
            return json.loads(owner.request("GET", "/api/avatar/wardrobe_buyer")[2])["avatar"]

        def closet():
            return WardrobePage(owner.request("GET", "/profile/wardrobe_buyer")[2]).collection

        original = dict(avatar(), face_width=1.03, build=0.97)
        self.assertEqual(owner.post_json("/avatar/save", {"avatar": original})[0], 200)
        before = closet()
        price = before["prices"]["sweater"]
        draft = dict(original, top="sweater", top_color=before["looks"][0]["top_color"])
        wear = {"previous": original, "avatar": draft}
        self.assertEqual(owner.post_json("/avatar/save", wear)[0], 403)
        order = dict(field="top", value="sweater", total=price, idem="wardrobe-sweater-001")
        self.assertEqual(owner.post_json("/shop/buy", dict(order, total=price - 1))[0], 409)
        self.assertEqual(closet()["balance"], 500)
        status, _, body = owner.post_json("/shop/buy", order)
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["price"], price)
        self.assertEqual(json.loads(body)["balance"], 500 - price)
        status, _, body = owner.post_json("/shop/buy", order)
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["replay"])
        purchased = closet()
        self.assertEqual(purchased["balance"], 500 - price)
        self.assertTrue(any(key == "sweater" and owned for _, key, _, owned in purchased["items"]))
        self.assertEqual(avatar(), original)
        self.assertEqual(owner.post_json("/avatar/save", wear)[0], 200)
        self.assertEqual(avatar(), draft)
        cards = WardrobePage(owner.request("GET", "/shop")[2]).cards
        self.assertEqual(cards["sweater"]["data-worn"], "1")
        coat = dict(draft, top="sofia_lilac", top_color=purchased["colors"]["sofia_lilac"])
        stale = {"previous": original, "avatar": coat}
        self.assertEqual(owner.post_json("/avatar/save", stale)[0], 409)
        self.assertEqual(avatar(), draft)
        self.assertEqual(closet()["favorite"], before["favorite"])
        self.assertEqual(owner.post_json("/avatar/save", dict(stale, previous=draft))[0], 200)
        self.assertEqual(avatar(), coat)
        self.assertEqual(closet()["favorite"], 2)


class FaceSettingsTest(unittest.TestCase):
    def test_contour_requires_scan_and_six_bounded_controls(self):
        original = dict(model_studio.DEFAULT, features=[0]*8)
        self.assertTrue(model_studio.is_model(original))
        self.assertTrue(model_studio.is_model(dict(original, contour=[-10, 10]*3)))
        self.assertFalse(model_studio.is_model(dict(model_studio.DEFAULT, contour=[0]*6)))
        for bad in ([], [0]*478, [0]*7, [0]*5, [11]*6, [-11]*6, [True]*6, [0.5]*6, None):
            self.assertFalse(model_studio.is_model(dict(original, contour=bad)))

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
