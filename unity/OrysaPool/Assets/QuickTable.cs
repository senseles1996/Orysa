using System;

// Coordinate system and stroke units match chat_pool.py. No Unity dependencies.
public sealed class QuickTable
{
    public double[] x = new double[8], y = new double[8];
    double[] u = new double[8], v = new double[8];
    public int[] score = new int[2];
    public int turn = 1, winner = -1, shots, ticks;
    public bool moving, solo;
    double side, top, pending, ax, ay;
    int pots;

    public QuickTable()
    {
        Place(0,120,315); Place(1,120,124); Place(2,111.9,110);
        Place(3,128.1,110); Place(4,103.8,96); Place(5,120,96);
        Place(6,136.2,96); Place(7,120,79.8);
    }

    void Place(int i,double a,double b) { x[i]=a; y[i]=b; }

    public bool Shoot(int angle,int power,int english,int follow)
    {
        if(moving || winner>=0 || angle<0 || angle>=3600 || power<1 || power>100 ||
           Math.Abs((double)english)>100 || Math.Abs((double)follow)>100) return false;
        double r=Math.Sqrt(english*english+follow*follow);
        if(r>100) { english=(int)(100*english/r); follow=(int)(100*follow/r); }
        double speed=(45+5.75*power)/Math.Sqrt(1+.12*(english*english+follow*follow)/10000);
        side=.62*speed*english/100; top=follow/100.0; pending=0;
        double a=angle/10.0*(Math.PI/180);
        u[0]=speed*Math.Sin(a); v[0]=-speed*Math.Cos(a);
        moving=true; ticks=pots=0; shots++;
        return true;
    }

    void Wall(int i)
    {
        for(int k=0;k<2;k++)
        {
            double p=k==0?x[i]:y[i], max=k==0?232:412;
            if(p>=8 && p<=max) continue;
            double sign=p<8?-1:1, n=k==0?u[i]:v[i];
            if(k==0) x[i]=p<8?8:max; else y[i]=p<8?8:max;
            if(n*sign<=0) continue;
            if(i==0)
            {
                double s=k==0?sign:-sign, t=(k==0?v[i]:u[i])*s;
                double cap=Math.Sqrt(t*t+(1-.82*.82)*n*n);
                double j=Math.Sign(side)*Math.Min(Math.Abs(side)*2/7,.19*Math.Abs(n));
                j=Math.Min(cap-t,Math.Max(-cap-t,j));
                if(k==0) v[i]+=s*j; else u[i]+=s*j;
                side=.55*(side-2.5*j); top=pending=0;
            }
            if(k==0) u[i]*=-.82; else v[i]*=-.82;
        }
    }

    void Contact(int i,int j)
    {
        double dx=x[j]-x[i], dy=y[j]-y[i], d2=dx*dx+dy*dy;
        if(d2>=256) return;
        double du=u[i]-u[j], dv=v[i]-v[j], dot=du*dx+dv*dy, gap=256-d2;
        double dt=dot>0?gap/(Math.Sqrt(dot*dot+(du*du+dv*dv)*gap)+dot):0;
        double nx,ny;
        if(dt>0 && dt<=1.0/144)
        {
            nx=(dx+du*dt)/16; ny=(dy+dv*dt)/16;
        }
        else
        {
            dt=0;
            double d=Math.Sqrt(d2), shift=(16-d)*.5;
            nx=d>0?dx/d:1; ny=d>0?dy/d:0;
            x[i]-=shift*nx; y[i]-=shift*ny; x[j]+=shift*nx; y[j]+=shift*ny;
        }
        double approach=du*nx+dv*ny;
        if(approach<=0) return;
        if(i==0)
        {
            pending=(2.0/7)*top*Math.Min(approach,Math.Max(0.0,u[i]*nx+v[i]*ny));
            ax=nx; ay=ny; top=0; side*=.92;
        }
        double impulse=approach*(1+.965)*.5, a=impulse*nx, b=impulse*ny;
        u[i]-=a; v[i]-=b; u[j]+=a; v[j]+=b;
        x[i]-=a*dt; y[i]-=b*dt; x[j]+=a*dt; y[j]+=b*dt;
    }

    public void Step()
    {
        if(!moving) return;
        ticks++;
        for(int i=0;i<8;i++)
        {
            if(x[i]<0 || (u[i]==0 && v[i]==0)) continue;
            x[i]+=u[i]/144; y[i]+=v[i]/144;
            double a=Math.Min(x[i],240-x[i]), b=Math.Min(y[i],Math.Min(Math.Abs(y[i]-210),420-y[i]));
            if(a*a+b*b<=196) { Place(i,-1,-1); if(i>0) pots++; }
            else Wall(i);
        }
        for(int i=0;i<8;i++) if(x[i]>=0)
            for(int j=i+1;j<8;j++) if(x[j]>=0) Contact(i,j);
        moving=false;
        for(int i=0;i<8;i++) if(x[i]>=0)
        {
            Wall(i);
            if(i==0)
            {
                side*=.997; top*=.996;
                double change=Math.Sign(pending)*Math.Min(Math.Abs(pending),1280.0/144);
                u[i]+=ax*change; v[i]+=ay*change; pending-=change;
                if(pending!=0) moving=true;
            }
            double speed=Math.Sqrt(u[i]*u[i]+v[i]*v[i]), drag=157.0/144;
            if(speed<=drag) u[i]=v[i]=0;
            else { u[i]*=1-drag/speed; v[i]*=1-drag/speed; moving=true; }
        }
        if(!moving || ticks>=576) Finish();
    }

    void Finish()
    {
        moving=false;
        for(int i=0;i<8;i++)
        {
            u[i]=v[i]=0;
            x[i]=Math.Round(x[i],3); y[i]=Math.Round(y[i],3);
        }
        bool scratch=x[0]<0;
        if(scratch)
        {
            for(int k=0;k<14;k++)
            {
                int m=k%7;
                double a=120+((m+1)/2)*(m%2==1?-21:21), b=k<7?315:336;
                bool clear=true;
                for(int j=1;j<8;j++)
                    if((x[j]-a)*(x[j]-a)+(y[j]-b)*(y[j]-b)<=16.2*16.2) clear=false;
                if(clear) { Place(0,a,b); break; }
            }
        }
        int recipient=scratch && !solo?1-turn:turn;
        score[recipient]+=pots;
        if(!solo && (scratch || pots==0)) turn=1-turn;
        if(score[recipient]>=(solo?7:4)) winner=recipient;
    }
}
