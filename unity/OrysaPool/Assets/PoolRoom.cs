using UnityEngine;

public sealed class PoolRoom : MonoBehaviour
{
    public Material finish;
    Camera view;
    QuickTable table = new QuickTable { solo=true };
    readonly Transform[] balls=new Transform[8], shadows=new Transform[8];
    Transform cue, guide, tip;
    Vector2 startPoint;
    Vector2 aim=Vector2.up, spin;
    float debt, pull, scale;
    Rect safe;
    int pointer=-1, action;
    bool confirm;
    float cancelAt;
    readonly Color gold=new Color(1,.76f,.4f);
    static Vector3 At(float x,float y,float h=0) => new Vector3(x-120,h,210-y);

    Transform Shape(PrimitiveType kind,Vector3 p,Vector3 size,string hex,float smooth=.3f)
    {
        var go=GameObject.CreatePrimitive(kind);
        Destroy(go.GetComponent<Collider>());
        var t=go.transform;
        t.SetParent(transform,false);
        t.localPosition=p; t.localScale=size;
        ColorUtility.TryParseHtmlString("#"+hex,out var color);
        var m=new Material(finish){color=color};
        m.SetFloat("_Glossiness",smooth);
        go.GetComponent<Renderer>().sharedMaterial=m;
        return t;
    }

    void Start()
    {
        Application.targetFrameRate=60;
        view=new GameObject("Overhead").AddComponent<Camera>();
        // The camera needs its own transform, independent of the table.
        view.transform.position=new Vector3(0,600,0);
        view.transform.rotation=Quaternion.Euler(90,0,0);
        view.orthographic=true;
        view.clearFlags=CameraClearFlags.SolidColor;
        view.backgroundColor=new Color(.028f,.046f,.083f);
        var key=new GameObject("Softbox").AddComponent<Light>();
        key.type=LightType.Directional;
        key.transform.rotation=Quaternion.Euler(55,-34,0);
        key.intensity=1.18f;
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.56f,.6f,.68f);
        var box=PrimitiveType.Cube;
        Shape(box,At(120,210,-10),new Vector3(277,14,457),"192438");
        Shape(box,At(120,210,-3),new Vector3(265,3,445),"BF9153");
        Shape(box,At(120,210,-1),new Vector3(260,2,440),"0B7068");
        foreach(int x in new[]{0,240})
        {
            foreach(int y in new[]{0,210,420})
            {
                Shape(PrimitiveType.Cylinder,At(x,y,.3f),new Vector3(31,.2f,31),"AF8046");
                Shape(PrimitiveType.Cylinder,At(x,y,.7f),new Vector3(28,.2f,28),"070B15");
            }
            foreach(int y in new[]{105,315})
                Shape(box,At(x==0?-5:245,y,3),new Vector3(10,6,174),"084841");
            for(int j=1;j<8;j++) if(j!=4)
                Shape(box,At(x==0?-15:255,j*52.5f,0),new Vector3(2,1,2),"FFD891").Rotate(0,45,0);
        }
        foreach(int y in new[]{-5,425})
            Shape(box,At(120,y,3),new Vector3(204,6,10),"084841");
        string[] colors={"FFF9E9","FFC327","2962EF","ED344C","963CEF","FF7028","22D691","9D1738"};
        for(int i=0;i<8;i++)
        {
            balls[i]=Shape(PrimitiveType.Sphere,Vector3.zero,Vector3.one*16,colors[i],.79f);
            shadows[i]=Shape(PrimitiveType.Cylinder,Vector3.zero,new Vector3(16,.05f,16),"064E48");
        }
        cue=Shape(box,Vector3.zero,new Vector3(2.7f,2,116),"EFC387");
        guide=Shape(box,Vector3.zero,Vector3.one,"99EFD6");
        tip=Shape(box,Vector3.zero,new Vector3(3,2,4),"412F25");
        disc=new Texture2D(128,128,TextureFormat.RGBA32,false);
        for(int y=0;y<128;y++) for(int x=0;x<128;x++)
        {
            float r=new Vector2(x-63.5f,y-63.5f).magnitude;
            disc.SetPixel(x,y,new Color(1,1,1,Mathf.Clamp01(63-r)));
        }
        disc.Apply();
        sticks=new[]{cue,guide,tip};
        Layout(); DrawTable();
    }

    void Layout()
    {
        Rect r=Screen.safeArea;
        scale=Mathf.Min(r.width/320,r.height/630);
        safe=new Rect(r.x,Screen.height-r.yMax,r.width,r.height);
        view.orthographicSize=Screen.height/(2*scale);
        view.transform.position=new Vector3((Screen.width/2f-r.center.x)/scale,600,
            (Screen.height/2f-r.center.y)/scale);
    }

    Vector2 Point(int i) => new Vector2((float)table.x[i]-120,210-(float)table.y[i]);
    static Vector3 Lift(Vector2 p,float h) => new Vector3(p.x,h,p.y);
    void DrawTable()
    {
        for(int i=0;i<8;i++)
        {
            bool live=table.x[i]>=0;
            balls[i].gameObject.SetActive(live); shadows[i].gameObject.SetActive(live);
            if(!live) continue;
            Vector3 p=Lift(Point(i),8), step=p-balls[i].position;
            balls[i].position=p;
            if(step.sqrMagnitude<400) balls[i].Rotate(Vector3.Cross(Vector3.up,step),step.magnitude* Mathf.Rad2Deg/8,Space.World);
            shadows[i].position=p+new Vector3(1,-7.85f,-1);
        }
        bool ready=!table.moving && table.winner<0;
        foreach(Transform t in sticks) t.gameObject.SetActive(ready);
        if(!ready) return;
        Vector2 origin=Point(0);
        float length=480;
        for(int i=1;i<8;i++) if(table.x[i]>=0)
        {
            Vector2 d=Point(i)-origin;
            float along=Vector2.Dot(d,aim), miss=d.sqrMagnitude-along*along;
            if(along>0 && miss<256) length=Mathf.Min(length,along-Mathf.Sqrt(256-miss));
        }
        for(int k=0;k<2;k++) if(Mathf.Abs(aim[k])>.0001f)
            length=Mathf.Min(length,((k==0?112:202)*Mathf.Sign(aim[k])-origin[k])/aim[k]);
        length=Mathf.Max(0,length);
        guide.localScale=new Vector3(.75f,.3f,length);
        guide.position=Lift(origin+aim*length*.5f,1);
        cue.position=Lift(origin-aim*(72+pull*.4f),10);
        tip.position=Lift(origin-aim*(12+pull*.4f),10);
        foreach(Transform t in sticks) t.forward=Lift(aim,0);
    }
    Transform[] sticks;
    Texture2D disc;
    void OnDestroy()
    {
        if(disc) Destroy(disc);
        foreach(Transform part in transform)
        {
            var renderer=part.GetComponent<Renderer>();
            if(renderer) Destroy(renderer.sharedMaterial);
        }
    }
    void Cancel() { pointer=-1; action=0; pull=0; }
    void OnApplicationFocus(bool focus) { if(!focus) Cancel(); }
    void Handle(Vector2 screen,bool down,bool up,bool cancelled,int id)
    {
        Vector2 p=(screen-Screen.safeArea.center)/scale;
        if(down && pointer==-1 && !table.moving && table.winner<0)
        {
            if(p.y < -235 && (p-new Vector2(0,-272)).magnitude<36) action=3;
            else if(Mathf.Abs(p.y)<231) action=(p-Point(0)).magnitude<23?1:2;
            else return;
            pointer=id; startPoint=p;
        }
        if(pointer!=id) return;
        if(cancelled) { Cancel(); return; }
        Vector2 delta=p-Point(0);
        if(action==3) spin=Vector2.ClampMagnitude((p-new Vector2(0,-272))/27,1);
        if(action==2 && delta.magnitude>3) aim=delta.normalized;
        if(action==1)
        {
            pull=(p-startPoint).magnitude<6?0:Mathf.Clamp((delta.magnitude-7)*1.3f,0,100);
            if(pull>0) aim=-delta.normalized;
            if(up && pull>=1)
            {
                int angle=(Mathf.RoundToInt(Mathf.Atan2(aim.x,aim.y)*Mathf.Rad2Deg*10)+3600)%3600;
                table.Shoot(angle,Mathf.RoundToInt(pull),Mathf.RoundToInt(spin.x*100),Mathf.RoundToInt(spin.y*100));
                spin=Vector2.zero; debt=0;
            }
        }
        if(up) Cancel();
    }

    void Update()
    {
        Layout();
        if(Time.unscaledTime>cancelAt) confirm=false;
        if(Input.touchCount>0)
        {
            for(int i=0;i<Input.touchCount;i++)
            {
                Touch t=Input.GetTouch(i);
                Handle(t.position,t.phase==TouchPhase.Began,t.phase==TouchPhase.Ended,t.phase==TouchPhase.Canceled,t.fingerId);
            }
        }
        else if(!Input.touchSupported || Application.isEditor)
            Handle(Input.mousePosition,Input.GetMouseButtonDown(0),Input.GetMouseButtonUp(0),false,10000);
        else Cancel();
        debt+=Time.deltaTime*144;
        while(table.moving && debt>=1) { table.Step(); debt--; }
        DrawTable();
    }

    void ResetRack(bool solo)
    {
        if(table.shots>0 && table.winner<0 && !confirm)
        { confirm=true; cancelAt=Time.unscaledTime+2; return; }
        table=new QuickTable{solo=solo}; aim=Vector2.up; spin=Vector2.zero; Cancel(); confirm=false;
    }

    void OnGUI()
    {
        if(scale<=0) return;
        var old=GUI.matrix;
        GUI.matrix=Matrix4x4.TRS(safe.center,Quaternion.identity,new Vector3(scale,scale,1));
        var label=new GUIStyle(GUI.skin.label){alignment=TextAnchor.MiddleCenter,fontSize=14,fontStyle=FontStyle.Bold};
        var button=new GUIStyle(GUI.skin.button){fontSize=12};
        GUI.color=gold;
        GUI.Label(new Rect(-150,-313,300,24),"O R Y S A    /    P O O L",label);
        GUI.color=Color.white;
        string status=table.solo?$"Тренування   {table.score[1]} / 7    ·    Удари {table.shots}":$"{table.score[0]}  :  {table.score[1]}    ·    Хід гравця {table.turn+1}";
        if(table.winner>=0) status=table.solo?"Стіл очищено!":$"Виграв гравець {table.winner+1}";
        GUI.Label(new Rect(-155,-290,310,24),status,label);
        label.fontSize=11;
        GUI.Label(new Rect(-160,-265,320,24),confirm?"Натисни ще раз для нової партії":pull>0?$"Сила   {pull:0}%":table.moving?"":table.winner>=0?"Нова партія внизу":"Відтягни білу кулю й відпусти",label);
        GUI.enabled=!table.moving && pointer==-1;
        if(GUI.Button(new Rect(-141,250,92,43),"Соло",button)) ResetRack(true);
        if(GUI.Button(new Rect(49,250,92,43),"Удвох",button)) ResetRack(false);
        GUI.enabled=true;
        GUI.DrawTexture(new Rect(-28,244,56,56),disc);
        GUI.color=new Color(.9f,.28f,.2f);
        GUI.DrawTexture(new Rect(spin.x*23-4,268-spin.y*23,8,8),disc);
        GUI.color=Color.white; GUI.matrix=old;
    }
}
