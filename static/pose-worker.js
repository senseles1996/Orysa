(()=>{var Z0=Object.create;var ac=Object.defineProperty;var J0=Object.getOwnPropertyDescriptor;var Q0=Object.getOwnPropertyNames;var tN=Object.getPrototypeOf,eN=Object.prototype.hasOwnProperty;var Fe=(r,t)=>()=>(t||r((t={exports:{}}).exports,t),t.exports),Et=(r,t)=>{for(var e in t)ac(r,e,{get:t[e],enumerable:!0})},rN=(r,t,e,o)=>{if(t&&typeof t=="object"||typeof t=="function")for(let n of Q0(t))!eN.call(r,n)&&n!==e&&ac(r,n,{get:()=>t[n],enumerable:!(o=J0(t,n))||o.enumerable});return r};var ic=(r,t,e)=>(e=r!=null?Z0(tN(r)):{},rN(t||!r||!r.__esModule?ac(e,"default",{value:r,enumerable:!0}):e,r));var Ku=Fe((OC,Uu)=>{Uu.exports=Ot;var _e=null;try{_e=new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array([0,97,115,109,1,0,0,0,1,13,2,96,0,1,127,96,4,127,127,127,127,1,127,3,7,6,0,1,1,1,1,1,6,6,1,127,1,65,0,11,7,50,6,3,109,117,108,0,1,5,100,105,118,95,115,0,2,5,100,105,118,95,117,0,3,5,114,101,109,95,115,0,4,5,114,101,109,95,117,0,5,8,103,101,116,95,104,105,103,104,0,0,10,191,1,6,4,0,35,0,11,36,1,1,126,32,0,173,32,1,173,66,32,134,132,32,2,173,32,3,173,66,32,134,132,126,34,4,66,32,135,167,36,0,32,4,167,11,36,1,1,126,32,0,173,32,1,173,66,32,134,132,32,2,173,32,3,173,66,32,134,132,127,34,4,66,32,135,167,36,0,32,4,167,11,36,1,1,126,32,0,173,32,1,173,66,32,134,132,32,2,173,32,3,173,66,32,134,132,128,34,4,66,32,135,167,36,0,32,4,167,11,36,1,1,126,32,0,173,32,1,173,66,32,134,132,32,2,173,32,3,173,66,32,134,132,129,34,4,66,32,135,167,36,0,32,4,167,11,36,1,1,126,32,0,173,32,1,173,66,32,134,132,32,2,173,32,3,173,66,32,134,132,130,34,4,66,32,135,167,36,0,32,4,167,11])),{}).exports}catch{}function Ot(r,t,e){this.low=r|0,this.high=t|0,this.unsigned=!!e}Ot.prototype.__isLong__;Object.defineProperty(Ot.prototype,"__isLong__",{value:!0});function Se(r){return(r&&r.__isLong__)===!0}Ot.isLong=Se;var Pu={},Bu={};function to(r,t){var e,o,n;return t?(r>>>=0,(n=0<=r&&r<256)&&(o=Bu[r],o)?o:(e=Rt(r,(r|0)<0?-1:0,!0),n&&(Bu[r]=e),e)):(r|=0,(n=-128<=r&&r<128)&&(o=Pu[r],o)?o:(e=Rt(r,r<0?-1:0,!1),n&&(Pu[r]=e),e))}Ot.fromInt=to;function Oe(r,t){if(isNaN(r))return t?Qr:Re;if(t){if(r<0)return Qr;if(r>=Gu)return Hu}else{if(r<=-zu)return Te;if(r+1>=zu)return qu}return r<0?Oe(-r,t).neg():Rt(r%Oo|0,r/Oo|0,t)}Ot.fromNumber=Oe;function Rt(r,t,e){return new Ot(r,t,e)}Ot.fromBits=Rt;var xi=Math.pow;function Sc(r,t,e){if(r.length===0)throw Error("empty string");if(r==="NaN"||r==="Infinity"||r==="+Infinity"||r==="-Infinity")return Re;if(typeof t=="number"?(e=t,t=!1):t=!!t,e=e||10,e<2||36<e)throw RangeError("radix");var o;if((o=r.indexOf("-"))>0)throw Error("interior hyphen");if(o===0)return Sc(r.substring(1),t,e).neg();for(var n=Oe(xi(e,8)),s=Re,a=0;a<r.length;a+=8){var i=Math.min(8,r.length-a),p=parseInt(r.substring(a,a+i),e);if(i<8){var c=Oe(xi(e,i));s=s.mul(c).add(Oe(p))}else s=s.mul(n),s=s.add(Oe(p))}return s.unsigned=t,s}Ot.fromString=Sc;function qe(r,t){return typeof r=="number"?Oe(r,t):typeof r=="string"?Sc(r,t):Rt(r.low,r.high,typeof t=="boolean"?t:r.unsigned)}Ot.fromValue=qe;var Vu=65536,vN=1<<24,Oo=Vu*Vu,Gu=Oo*Oo,zu=Gu/2,Lu=to(vN),Re=to(0);Ot.ZERO=Re;var Qr=to(0,!0);Ot.UZERO=Qr;var _o=to(1);Ot.ONE=_o;var Wu=to(1,!0);Ot.UONE=Wu;var Tc=to(-1);Ot.NEG_ONE=Tc;var qu=Rt(-1,2147483647,!1);Ot.MAX_VALUE=qu;var Hu=Rt(-1,-1,!0);Ot.MAX_UNSIGNED_VALUE=Hu;var Te=Rt(0,-2147483648,!1);Ot.MIN_VALUE=Te;var Y=Ot.prototype;Y.toInt=function(){return this.unsigned?this.low>>>0:this.low};Y.toNumber=function(){return this.unsigned?(this.high>>>0)*Oo+(this.low>>>0):this.high*Oo+(this.low>>>0)};Y.toString=function(t){if(t=t||10,t<2||36<t)throw RangeError("radix");if(this.isZero())return"0";if(this.isNegative())if(this.eq(Te)){var e=Oe(t),o=this.div(e),n=o.mul(e).sub(this);return o.toString(t)+n.toInt().toString(t)}else return"-"+this.neg().toString(t);for(var s=Oe(xi(t,6),this.unsigned),a=this,i="";;){var p=a.div(s),c=a.sub(p.mul(s)).toInt()>>>0,l=c.toString(t);if(a=p,a.isZero())return l+i;for(;l.length<6;)l="0"+l;i=""+l+i}};Y.getHighBits=function(){return this.high};Y.getHighBitsUnsigned=function(){return this.high>>>0};Y.getLowBits=function(){return this.low};Y.getLowBitsUnsigned=function(){return this.low>>>0};Y.getNumBitsAbs=function(){if(this.isNegative())return this.eq(Te)?64:this.neg().getNumBitsAbs();for(var t=this.high!=0?this.high:this.low,e=31;e>0&&(t&1<<e)==0;e--);return this.high!=0?e+33:e+1};Y.isZero=function(){return this.high===0&&this.low===0};Y.eqz=Y.isZero;Y.isNegative=function(){return!this.unsigned&&this.high<0};Y.isPositive=function(){return this.unsigned||this.high>=0};Y.isOdd=function(){return(this.low&1)===1};Y.isEven=function(){return(this.low&1)===0};Y.equals=function(t){return Se(t)||(t=qe(t)),this.unsigned!==t.unsigned&&this.high>>>31===1&&t.high>>>31===1?!1:this.high===t.high&&this.low===t.low};Y.eq=Y.equals;Y.notEquals=function(t){return!this.eq(t)};Y.neq=Y.notEquals;Y.ne=Y.notEquals;Y.lessThan=function(t){return this.comp(t)<0};Y.lt=Y.lessThan;Y.lessThanOrEqual=function(t){return this.comp(t)<=0};Y.lte=Y.lessThanOrEqual;Y.le=Y.lessThanOrEqual;Y.greaterThan=function(t){return this.comp(t)>0};Y.gt=Y.greaterThan;Y.greaterThanOrEqual=function(t){return this.comp(t)>=0};Y.gte=Y.greaterThanOrEqual;Y.ge=Y.greaterThanOrEqual;Y.compare=function(t){if(Se(t)||(t=qe(t)),this.eq(t))return 0;var e=this.isNegative(),o=t.isNegative();return e&&!o?-1:!e&&o?1:this.unsigned?t.high>>>0>this.high>>>0||t.high===this.high&&t.low>>>0>this.low>>>0?-1:1:this.sub(t).isNegative()?-1:1};Y.comp=Y.compare;Y.negate=function(){return!this.unsigned&&this.eq(Te)?Te:this.not().add(_o)};Y.neg=Y.negate;Y.add=function(t){Se(t)||(t=qe(t));var e=this.high>>>16,o=this.high&65535,n=this.low>>>16,s=this.low&65535,a=t.high>>>16,i=t.high&65535,p=t.low>>>16,c=t.low&65535,l=0,u=0,m=0,f=0;return f+=s+c,m+=f>>>16,f&=65535,m+=n+p,u+=m>>>16,m&=65535,u+=o+i,l+=u>>>16,u&=65535,l+=e+a,l&=65535,Rt(m<<16|f,l<<16|u,this.unsigned)};Y.subtract=function(t){return Se(t)||(t=qe(t)),this.add(t.neg())};Y.sub=Y.subtract;Y.multiply=function(t){if(this.isZero())return Re;if(Se(t)||(t=qe(t)),_e){var e=_e.mul(this.low,this.high,t.low,t.high);return Rt(e,_e.get_high(),this.unsigned)}if(t.isZero())return Re;if(this.eq(Te))return t.isOdd()?Te:Re;if(t.eq(Te))return this.isOdd()?Te:Re;if(this.isNegative())return t.isNegative()?this.neg().mul(t.neg()):this.neg().mul(t).neg();if(t.isNegative())return this.mul(t.neg()).neg();if(this.lt(Lu)&&t.lt(Lu))return Oe(this.toNumber()*t.toNumber(),this.unsigned);var o=this.high>>>16,n=this.high&65535,s=this.low>>>16,a=this.low&65535,i=t.high>>>16,p=t.high&65535,c=t.low>>>16,l=t.low&65535,u=0,m=0,f=0,h=0;return h+=a*l,f+=h>>>16,h&=65535,f+=s*l,m+=f>>>16,f&=65535,f+=a*c,m+=f>>>16,f&=65535,m+=n*l,u+=m>>>16,m&=65535,m+=s*c,u+=m>>>16,m&=65535,m+=a*p,u+=m>>>16,m&=65535,u+=o*l+n*c+s*p+a*i,u&=65535,Rt(f<<16|h,u<<16|m,this.unsigned)};Y.mul=Y.multiply;Y.divide=function(t){if(Se(t)||(t=qe(t)),t.isZero())throw Error("division by zero");if(_e){if(!this.unsigned&&this.high===-2147483648&&t.low===-1&&t.high===-1)return this;var e=(this.unsigned?_e.div_u:_e.div_s)(this.low,this.high,t.low,t.high);return Rt(e,_e.get_high(),this.unsigned)}if(this.isZero())return this.unsigned?Qr:Re;var o,n,s;if(this.unsigned){if(t.unsigned||(t=t.toUnsigned()),t.gt(this))return Qr;if(t.gt(this.shru(1)))return Wu;s=Qr}else{if(this.eq(Te)){if(t.eq(_o)||t.eq(Tc))return Te;if(t.eq(Te))return _o;var a=this.shr(1);return o=a.div(t).shl(1),o.eq(Re)?t.isNegative()?_o:Tc:(n=this.sub(t.mul(o)),s=o.add(n.div(t)),s)}else if(t.eq(Te))return this.unsigned?Qr:Re;if(this.isNegative())return t.isNegative()?this.neg().div(t.neg()):this.neg().div(t).neg();if(t.isNegative())return this.div(t.neg()).neg();s=Re}for(n=this;n.gte(t);){o=Math.max(1,Math.floor(n.toNumber()/t.toNumber()));for(var i=Math.ceil(Math.log(o)/Math.LN2),p=i<=48?1:xi(2,i-48),c=Oe(o),l=c.mul(t);l.isNegative()||l.gt(n);)o-=p,c=Oe(o,this.unsigned),l=c.mul(t);c.isZero()&&(c=_o),s=s.add(c),n=n.sub(l)}return s};Y.div=Y.divide;Y.modulo=function(t){if(Se(t)||(t=qe(t)),_e){var e=(this.unsigned?_e.rem_u:_e.rem_s)(this.low,this.high,t.low,t.high);return Rt(e,_e.get_high(),this.unsigned)}return this.sub(this.div(t).mul(t))};Y.mod=Y.modulo;Y.rem=Y.modulo;Y.not=function(){return Rt(~this.low,~this.high,this.unsigned)};Y.and=function(t){return Se(t)||(t=qe(t)),Rt(this.low&t.low,this.high&t.high,this.unsigned)};Y.or=function(t){return Se(t)||(t=qe(t)),Rt(this.low|t.low,this.high|t.high,this.unsigned)};Y.xor=function(t){return Se(t)||(t=qe(t)),Rt(this.low^t.low,this.high^t.high,this.unsigned)};Y.shiftLeft=function(t){return Se(t)&&(t=t.toInt()),(t&=63)===0?this:t<32?Rt(this.low<<t,this.high<<t|this.low>>>32-t,this.unsigned):Rt(0,this.low<<t-32,this.unsigned)};Y.shl=Y.shiftLeft;Y.shiftRight=function(t){return Se(t)&&(t=t.toInt()),(t&=63)===0?this:t<32?Rt(this.low>>>t|this.high<<32-t,this.high>>t,this.unsigned):Rt(this.high>>t-32,this.high>=0?0:-1,this.unsigned)};Y.shr=Y.shiftRight;Y.shiftRightUnsigned=function(t){if(Se(t)&&(t=t.toInt()),t&=63,t===0)return this;var e=this.high;if(t<32){var o=this.low;return Rt(o>>>t|e<<32-t,e>>>t,this.unsigned)}else return t===32?Rt(e,0,this.unsigned):Rt(e>>>t-32,0,this.unsigned)};Y.shru=Y.shiftRightUnsigned;Y.shr_u=Y.shiftRightUnsigned;Y.toSigned=function(){return this.unsigned?Rt(this.low,this.high,!1):this};Y.toUnsigned=function(){return this.unsigned?this:Rt(this.low,this.high,!0)};Y.toBytes=function(t){return t?this.toBytesLE():this.toBytesBE()};Y.toBytesLE=function(){var t=this.high,e=this.low;return[e&255,e>>>8&255,e>>>16&255,e>>>24,t&255,t>>>8&255,t>>>16&255,t>>>24]};Y.toBytesBE=function(){var t=this.high,e=this.low;return[t>>>24,t>>>16&255,t>>>8&255,t&255,e>>>24,e>>>16&255,e>>>8&255,e&255]};Ot.fromBytes=function(t,e,o){return o?Ot.fromBytesLE(t,e):Ot.fromBytesBE(t,e)};Ot.fromBytesLE=function(t,e){return new Ot(t[0]|t[1]<<8|t[2]<<16|t[3]<<24,t[4]|t[5]<<8|t[6]<<16|t[7]<<24,e)};Ot.fromBytesBE=function(t,e){return new Ot(t[4]<<24|t[5]<<16|t[6]<<8|t[7],t[0]<<24|t[1]<<16|t[2]<<8|t[3],e)}});var Mm=Fe(()=>{});var Pm=Fe(()=>{});var Nd=Fe((bd,al)=>{(function(r,t,e){function o(i){var p=this,c=a();p.next=function(){var l=2091639*p.s0+p.c*23283064365386963e-26;return p.s0=p.s1,p.s1=p.s2,p.s2=l-(p.c=l|0)},p.c=1,p.s0=c(" "),p.s1=c(" "),p.s2=c(" "),p.s0-=c(i),p.s0<0&&(p.s0+=1),p.s1-=c(i),p.s1<0&&(p.s1+=1),p.s2-=c(i),p.s2<0&&(p.s2+=1),c=null}function n(i,p){return p.c=i.c,p.s0=i.s0,p.s1=i.s1,p.s2=i.s2,p}function s(i,p){var c=new o(i),l=p&&p.state,u=c.next;return u.int32=function(){return c.next()*4294967296|0},u.double=function(){return u()+(u()*2097152|0)*11102230246251565e-32},u.quick=u,l&&(typeof l=="object"&&n(l,c),u.state=function(){return n(c,{})}),u}function a(){var i=4022871197,p=function(c){c=String(c);for(var l=0;l<c.length;l++){i+=c.charCodeAt(l);var u=.02519603282416938*i;i=u>>>0,u-=i,u*=i,i=u>>>0,u-=i,i+=u*4294967296}return(i>>>0)*23283064365386963e-26};return p}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.alea=s})(bd,typeof al=="object"&&al,typeof define=="function"&&define)});var Td=Fe((wd,il)=>{(function(r,t,e){function o(a){var i=this,p="";i.x=0,i.y=0,i.z=0,i.w=0,i.next=function(){var l=i.x^i.x<<11;return i.x=i.y,i.y=i.z,i.z=i.w,i.w^=i.w>>>19^l^l>>>8},a===(a|0)?i.x=a:p+=a;for(var c=0;c<p.length+64;c++)i.x^=p.charCodeAt(c)|0,i.next()}function n(a,i){return i.x=a.x,i.y=a.y,i.z=a.z,i.w=a.w,i}function s(a,i){var p=new o(a),c=i&&i.state,l=function(){return(p.next()>>>0)/4294967296};return l.double=function(){do var u=p.next()>>>11,m=(p.next()>>>0)/4294967296,f=(u+m)/(1<<21);while(f===0);return f},l.int32=p.next,l.quick=l,c&&(typeof c=="object"&&n(c,p),l.state=function(){return n(p,{})}),l}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.xor128=s})(wd,typeof il=="object"&&il,typeof define=="function"&&define)});var Id=Fe((Sd,pl)=>{(function(r,t,e){function o(a){var i=this,p="";i.next=function(){var l=i.x^i.x>>>2;return i.x=i.y,i.y=i.z,i.z=i.w,i.w=i.v,(i.d=i.d+362437|0)+(i.v=i.v^i.v<<4^(l^l<<1))|0},i.x=0,i.y=0,i.z=0,i.w=0,i.v=0,a===(a|0)?i.x=a:p+=a;for(var c=0;c<p.length+64;c++)i.x^=p.charCodeAt(c)|0,c==p.length&&(i.d=i.x<<10^i.x>>>4),i.next()}function n(a,i){return i.x=a.x,i.y=a.y,i.z=a.z,i.w=a.w,i.v=a.v,i.d=a.d,i}function s(a,i){var p=new o(a),c=i&&i.state,l=function(){return(p.next()>>>0)/4294967296};return l.double=function(){do var u=p.next()>>>11,m=(p.next()>>>0)/4294967296,f=(u+m)/(1<<21);while(f===0);return f},l.int32=p.next,l.quick=l,c&&(typeof c=="object"&&n(c,p),l.state=function(){return n(p,{})}),l}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.xorwow=s})(Sd,typeof pl=="object"&&pl,typeof define=="function"&&define)});var vd=Fe((kd,cl)=>{(function(r,t,e){function o(a){var i=this;i.next=function(){var c=i.x,l=i.i,u,m,f;return u=c[l],u^=u>>>7,m=u^u<<24,u=c[l+1&7],m^=u^u>>>10,u=c[l+3&7],m^=u^u>>>3,u=c[l+4&7],m^=u^u<<7,u=c[l+7&7],u=u^u<<13,m^=u^u<<9,c[l]=m,i.i=l+1&7,m};function p(c,l){var u,m,f=[];if(l===(l|0))m=f[0]=l;else for(l=""+l,u=0;u<l.length;++u)f[u&7]=f[u&7]<<15^l.charCodeAt(u)+f[u+1&7]<<13;for(;f.length<8;)f.push(0);for(u=0;u<8&&f[u]===0;++u);for(u==8?m=f[7]=-1:m=f[u],c.x=f,c.i=0,u=256;u>0;--u)c.next()}p(i,a)}function n(a,i){return i.x=a.x.slice(),i.i=a.i,i}function s(a,i){a==null&&(a=+new Date);var p=new o(a),c=i&&i.state,l=function(){return(p.next()>>>0)/4294967296};return l.double=function(){do var u=p.next()>>>11,m=(p.next()>>>0)/4294967296,f=(u+m)/(1<<21);while(f===0);return f},l.int32=p.next,l.quick=l,c&&(c.x&&n(c,p),l.state=function(){return n(p,{})}),l}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.xorshift7=s})(kd,typeof cl=="object"&&cl,typeof define=="function"&&define)});var Ad=Fe((Ed,ll)=>{(function(r,t,e){function o(a){var i=this;i.next=function(){var c=i.w,l=i.X,u=i.i,m,f;return i.w=c=c+1640531527|0,f=l[u+34&127],m=l[u=u+1&127],f^=f<<13,m^=m<<17,f^=f>>>15,m^=m>>>12,f=l[u]=f^m,i.i=u,f+(c^c>>>16)|0};function p(c,l){var u,m,f,h,x,d=[],b=128;for(l===(l|0)?(m=l,l=null):(l=l+"\0",m=0,b=Math.max(b,l.length)),f=0,h=-32;h<b;++h)l&&(m^=l.charCodeAt((h+32)%l.length)),h===0&&(x=m),m^=m<<10,m^=m>>>15,m^=m<<4,m^=m>>>13,h>=0&&(x=x+1640531527|0,u=d[h&127]^=m+x,f=u==0?f+1:0);for(f>=128&&(d[(l&&l.length||0)&127]=-1),f=127,h=512;h>0;--h)m=d[f+34&127],u=d[f=f+1&127],m^=m<<13,u^=u<<17,m^=m>>>15,u^=u>>>12,d[f]=m^u;c.w=x,c.X=d,c.i=f}p(i,a)}function n(a,i){return i.i=a.i,i.w=a.w,i.X=a.X.slice(),i}function s(a,i){a==null&&(a=+new Date);var p=new o(a),c=i&&i.state,l=function(){return(p.next()>>>0)/4294967296};return l.double=function(){do var u=p.next()>>>11,m=(p.next()>>>0)/4294967296,f=(u+m)/(1<<21);while(f===0);return f},l.int32=p.next,l.quick=l,c&&(c.X&&n(c,p),l.state=function(){return n(p,{})}),l}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.xor4096=s})(Ed,typeof ll=="object"&&ll,typeof define=="function"&&define)});var Cd=Fe(($d,ul)=>{(function(r,t,e){function o(a){var i=this,p="";i.next=function(){var l=i.b,u=i.c,m=i.d,f=i.a;return l=l<<25^l>>>7^u,u=u-m|0,m=m<<24^m>>>8^f,f=f-l|0,i.b=l=l<<20^l>>>12^u,i.c=u=u-m|0,i.d=m<<16^u>>>16^f,i.a=f-l|0},i.a=0,i.b=0,i.c=-1640531527,i.d=1367130551,a===Math.floor(a)?(i.a=a/4294967296|0,i.b=a|0):p+=a;for(var c=0;c<p.length+20;c++)i.b^=p.charCodeAt(c)|0,i.next()}function n(a,i){return i.a=a.a,i.b=a.b,i.c=a.c,i.d=a.d,i}function s(a,i){var p=new o(a),c=i&&i.state,l=function(){return(p.next()>>>0)/4294967296};return l.double=function(){do var u=p.next()>>>11,m=(p.next()>>>0)/4294967296,f=(u+m)/(1<<21);while(f===0);return f},l.int32=p.next,l.quick=l,c&&(typeof c=="object"&&n(c,p),l.state=function(){return n(p,{})}),l}t&&t.exports?t.exports=s:e&&e.amd?e(function(){return s}):this.tychei=s})($d,typeof ul=="object"&&ul,typeof define=="function"&&define)});var Dd=Fe(()=>{});var _d=Fe((Fd,op)=>{(function(r,t,e){var o=256,n=6,s=52,a="random",i=e.pow(o,n),p=e.pow(2,s),c=p*2,l=o-1,u;function m(I,v,E){var A=[];v=v==!0?{entropy:!0}:v||{};var $=d(x(v.entropy?[I,k(t)]:I??b(),3),A),D=new f(A),_=function(){for(var O=D.g(n),R=i,z=0;O<p;)O=(O+z)*o,R*=o,z=D.g(1);for(;O>=c;)O/=2,R/=2,z>>>=1;return(O+z)/R};return _.int32=function(){return D.g(4)|0},_.quick=function(){return D.g(4)/4294967296},_.double=_,d(k(D.S),t),(v.pass||E||function(O,R,z,M){return M&&(M.S&&h(M,D),O.state=function(){return h(D,{})}),z?(e[a]=O,R):O})(_,$,"global"in v?v.global:this==e,v.state)}function f(I){var v,E=I.length,A=this,$=0,D=A.i=A.j=0,_=A.S=[];for(E||(I=[E++]);$<o;)_[$]=$++;for($=0;$<o;$++)_[$]=_[D=l&D+I[$%E]+(v=_[$])],_[D]=v;(A.g=function(O){for(var R,z=0,M=A.i,V=A.j,B=A.S;O--;)R=B[M=l&M+1],z=z*o+B[l&(B[M]=B[V=l&V+R])+(B[V]=R)];return A.i=M,A.j=V,z})(o)}function h(I,v){return v.i=I.i,v.j=I.j,v.S=I.S.slice(),v}function x(I,v){var E=[],A=typeof I,$;if(v&&A=="object")for($ in I)try{E.push(x(I[$],v-1))}catch{}return E.length?E:A=="string"?I:I+"\0"}function d(I,v){for(var E=I+"",A,$=0;$<E.length;)v[l&$]=l&(A^=v[l&$]*19)+E.charCodeAt($++);return k(v)}function b(){try{var I;return u&&(I=u.randomBytes)?I=I(o):(I=new Uint8Array(o),(r.crypto||r.msCrypto).getRandomValues(I)),k(I)}catch{var v=r.navigator,E=v&&v.plugins;return[+new Date,r,E,r.screen,k(t)]}}function k(I){return String.fromCharCode.apply(0,I)}if(d(e.random(),t),typeof op=="object"&&op.exports){op.exports=m;try{u=Dd()}catch{}}else typeof define=="function"&&define.amd?define(function(){return m}):e["seed"+a]=m})(typeof self<"u"?self:Fd,[],Math)});var ml=Fe((eH,Od)=>{var YS=Nd(),ZS=Td(),JS=Id(),QS=vd(),tI=Ad(),eI=Cd(),fo=_d();fo.alea=YS;fo.xor128=ZS;fo.xorwow=JS;fo.xorshift7=QS;fo.xor4096=tI;fo.tychei=eI;Od.exports=fo});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var sn=class{constructor(t,e){this.backend=t,this.dataMover=e,this.data=new WeakMap,this.dataIdsCount=0}get(t){return this.data.has(t)||this.dataMover.moveData(this.backend,t),this.data.get(t)}set(t,e){this.dataIdsCount++,this.data.set(t,e)}has(t){return this.data.has(t)}delete(t){return this.dataIdsCount--,this.data.delete(t)}numDataIds(){return this.dataIdsCount}},Xr=class{refCount(t){return Ne("refCount")}incRef(t){return Ne("incRef")}timerAvailable(){return!0}time(t){return Ne("time")}read(t){return Ne("read")}readSync(t){return Ne("readSync")}readToGPU(t,e){return Ne("readToGPU")}numDataIds(){return Ne("numDataIds")}disposeData(t,e){return Ne("disposeData")}write(t,e,o){return Ne("write")}move(t,e,o,n,s){return Ne("move")}createTensorFromGPUData(t,e,o){return Ne("createTensorFromGPUData")}memory(){return Ne("memory")}floatPrecision(){return Ne("floatPrecision")}epsilon(){return this.floatPrecision()===32?1e-7:1e-4}dispose(){return Ne("dispose")}};function Ne(r){throw new Error("'".concat(r,"' not yet implemented or not found in the registry. ")+"This kernel may not be supported by the tfjs backend you have chosen")}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yu(r){let t=r.length,e=0;for(;t>0;)e=Math.random()*t|0,t--,Ms(r,t,e)}function oN(r,t){if(r.length!==t.length)throw new Error("Array sizes must match to be shuffled together "+"First array length was ".concat(r.length)+"Second array length was ".concat(t.length));let e=r.length,o=0;for(;e>0;)o=Math.random()*e|0,e--,Ms(r,e,o),Ms(t,e,o)}function So(r,t,e){return Math.max(r,Math.min(t,e))}function nN(r){return r%2===0?r:r+1}function Ms(r,t,e){let o=r[t];r[t]=r[e],r[e]=o}function sN(r){let t=0;for(let e=0;e<r.length;e++)t+=r[e];return t}function aN(r,t){let e=Math.random();return t*e+(1-e)*r}function iN(r,t){let e=0;for(let o=0;o<r.length;o++){let n=Number(r[o])-Number(t[o]);e+=n*n}return e}function S(r,t){if(!r)throw new Error(typeof t=="string"?t:t())}function Pt(r,t,e=""){S(we(r,t),()=>e+" Shapes ".concat(r," and ").concat(t," must match"))}function Ee(r){S(r!=null,()=>"The input to the tensor constructor must be a non-null value.")}function ut(r){if(r.length===0)return 1;let t=r[0];for(let e=1;e<r.length;e++)t*=r[e];return t}function pN(r){return r.length===0}function pc(r,t){if(r===t)return!0;if(r==null||t==null||r.length!==t.length)return!1;for(let e=0;e<r.length;e++)if(r[e]!==null&&t[e]!==null&&r[e]!==t[e])return!1;return!0}function we(r,t){if(r===t)return!0;if(r==null||t==null||r.length!==t.length)return!1;for(let e=0;e<r.length;e++)if(r[e]!==t[e])return!1;return!0}function dr(r){return r%1===0}function cN(r){if(Math.tanh!=null)return Math.tanh(r);if(r===1/0)return 1;if(r===-1/0)return-1;{let t=Math.exp(2*r);return(t-1)/(t+1)}}function lN(r){let t=Math.ceil(Math.sqrt(r));return[t,Math.ceil(r/t)]}function uN(r){let t=new Uint32Array(r);for(let e=0;e<r;++e)t[e]=e;return yu(t),t}function Zr(r,t){return t<=r.length?r:r+" ".repeat(t-r.length)}function mN(r,t=n=>0,e,o){return new Promise((n,s)=>{let a=0,i=()=>{if(r()){n();return}a++;let p=t(a);if(e!=null&&a>=e){s();return}o!=null?o(i,p):setTimeout(i,p)};i()})}function fN(r,t){let e=1,o=-1;for(let s=0;s<r.length;++s)if(r[s]>=0)e*=r[s];else if(r[s]===-1){if(o!==-1)throw Error("Shapes can only have 1 implicit size. "+"Found -1 at dim ".concat(o," and dim ").concat(s));o=s}else if(r[s]<0)throw Error("Shapes can not be < 0. Found ".concat(r[s]," at dim ").concat(s));if(o===-1){if(t>0&&t!==e)throw Error("Size(".concat(t,") must match the product of shape ").concat(r));return r}if(e===0)throw Error("Cannot infer the missing size in [".concat(r,"] when ")+"there are 0 elements");if(t%e!==0)throw Error("The implicit shape can't be a fractional number. "+"Got ".concat(t," / ").concat(e));let n=r.slice();return n[o]=t/e,n}function Cr(r,t){let e=t.length;return r=r==null?t.map((o,n)=>n):[].concat(r),S(r.every(o=>o>=-e&&o<e),()=>"All values in axis param must be in range [-".concat(e,", ").concat(e,") but ")+"got axis ".concat(r)),S(r.every(o=>dr(o)),()=>"All values in axis param must be integers but "+"got axis ".concat(r)),r.map(o=>o<0?e+o:o)}function cc(r,t){let e=[],o=[],n=t!=null&&Array.isArray(t)&&t.length===0,s=t==null||n?null:Cr(t,r).sort(),a=0;for(let i=0;i<r.length;++i){if(s!=null){if(s[a]===i&&r[i]!==1)throw new Error("Can't squeeze axis ".concat(i," since its dim '").concat(r[i],"' is not 1"));(s[a]==null||s[a]>i)&&r[i]===1&&(e.push(r[i]),o.push(i)),s[a]<=i&&a++}r[i]!==1&&(e.push(r[i]),o.push(i))}return{newShape:e,keptDims:o}}function lc(r,t){return Ps(r,t)}function Ps(r,t){let e=null;if(r==null||r==="float32")e=new Float32Array(t);else if(r==="int32")e=new Int32Array(t);else if(r==="bool")e=new Uint8Array(t);else if(r==="string")e=new Array(t);else throw new Error("Unknown data type ".concat(r));return e}function uc(r,t){for(let e=0;e<r.length;e++){let o=r[e];if(isNaN(o)||!isFinite(o))throw Error("A tensor of type ".concat(t," being uploaded contains ").concat(o,"."))}}function mc(r){return r==="bool"||r==="complex64"||r==="float32"||r==="int32"||r==="string"}function dN(r,t){return!(t==="complex64"||t==="float32"&&r!=="complex64"||t==="int32"&&r!=="float32"&&r!=="complex64"||t==="bool"&&r==="bool")}function Io(r){if(r==="float32"||r==="int32")return 4;if(r==="complex64")return 8;if(r==="bool")return 1;throw new Error("Unknown dtype ".concat(r))}function fc(r){if(r==null)return 0;let t=0;return r.forEach(e=>t+=e.length),t}function ko(r){return typeof r=="string"||r instanceof String}function xu(r){return typeof r=="boolean"}function bu(r){return typeof r=="number"}function Dr(r){return Array.isArray(r)?Dr(r[0]):r instanceof Float32Array?"float32":r instanceof Int32Array||r instanceof Uint8Array||r instanceof Uint8ClampedArray?"int32":bu(r)?"float32":ko(r)?"string":xu(r)?"bool":"float32"}function vo(r){return!!(r&&r.constructor&&r.call&&r.apply)}function Eo(r,t){for(let e=t;e<r;++e)if(r%e===0)return e;return r}function Ye(r){let t=r.length;if(t<2)return[];let e=new Array(t-1);e[t-2]=r[t-1];for(let o=t-3;o>=0;--o)e[o]=e[o+1]*r[o+1];return e}function Nu(r,t,e,o=!1){let n=new Array;if(t.length===1){let s=t[0]*(o?2:1);for(let a=0;a<s;a++)n[a]=e[r+a]}else{let s=t[0],a=t.slice(1),i=a.reduce((p,c)=>p*c)*(o?2:1);for(let p=0;p<s;p++)n[p]=Nu(r+p*i,a,e,o)}return n}function Yr(r,t,e=!1){if(r.length===0)return t[0];let o=r.reduce((n,s)=>n*s)*(e?2:1);if(o===0)return[];if(o!==t.length)throw new Error("[".concat(r,"] does not match the input size ").concat(t.length).concat(e?" for a complex tensor":"","."));return Nu(0,r,t,e)}function hN(r,t){if(Array.isArray(r))return r;if(t==="float32")return r instanceof Float32Array?r:new Float32Array(r);if(t==="int32")return r instanceof Int32Array?r:new Int32Array(r);if(t==="bool"||t==="string")return Uint8Array.from(new Int32Array(r));throw new Error("Unknown dtype ".concat(t))}function an(r,t){let e=Ao(r,t);for(let o=0;o<e.length;o++)e[o]=1;return e}function Ao(r,t){if(t==null||t==="float32"||t==="complex64")return new Float32Array(r);if(t==="int32")return new Int32Array(r);if(t==="bool")return new Uint8Array(r);throw new Error("Unknown data type ".concat(t))}function gN(r,t){let e=r.reduce((o,n)=>o*n,1);if(t==null||t==="float32")return Yr(r,new Float32Array(e));if(t==="int32")return Yr(r,new Int32Array(e));if(t==="bool")return Yr(r,new Uint8Array(e));throw new Error("Unknown data type ".concat(t))}function Dt(r){r.forEach(t=>{S(Number.isInteger(t)&&t>=0,()=>"Tensor must have a shape comprised of positive integers but got "+"shape [".concat(r,"]."))})}function yN(r,t,e){if(t===0)return 0;if(t===1)return r[0];let o=r[r.length-1];for(let n=0;n<r.length-1;++n)o+=e[n]*r[n];return o}function xN(r,t,e){if(t===0)return[];if(t===1)return[r];let o=new Array(t);for(let n=0;n<o.length-1;++n)o[n]=Math.floor(r/e[n]),r-=o[n]*e[n];return o[o.length-1]=r,o}function Jr(r){return r&&r.then&&typeof r.then=="function"}/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var wu="tfjsflags",pn=class{constructor(t){this.global=t,this.flags={},this.flagRegistry={},this.urlFlags={},this.getQueryParams=NN,this.populateURLFlags()}setPlatform(t,e){this.platform!=null&&(rt().getBool("IS_TEST")||rt().getBool("PROD")||console.warn("Platform ".concat(this.platformName," has already been set. ")+"Overwriting the platform with ".concat(t,"."))),this.platformName=t,this.platform=e}registerFlag(t,e,o){if(this.flagRegistry[t]={evaluationFn:e,setHook:o},this.urlFlags[t]!=null){let n=this.urlFlags[t];rt().getBool("IS_TEST")||rt().getBool("PROD")||console.warn("Setting feature override from URL ".concat(t,": ").concat(n,".")),this.set(t,n)}}async getAsync(t){return t in this.flags?this.flags[t]:(this.flags[t]=await this.evaluateFlag(t),this.flags[t])}get(t){if(t in this.flags)return this.flags[t];let e=this.evaluateFlag(t);if(Jr(e))throw new Error("Flag ".concat(t," cannot be synchronously evaluated. ")+"Please use getAsync() instead.");return this.flags[t]=e,this.flags[t]}getNumber(t){return this.get(t)}getBool(t){return this.get(t)}getString(t){return this.get(t)}getFlags(){return this.flags}get features(){return this.flags}set(t,e){if(this.flagRegistry[t]==null)throw new Error("Cannot set flag ".concat(t," as it has not been registered."));this.flags[t]=e,this.flagRegistry[t].setHook!=null&&this.flagRegistry[t].setHook(e)}evaluateFlag(t){if(this.flagRegistry[t]==null)throw new Error("Cannot evaluate flag '".concat(t,"': no evaluation function found."));return this.flagRegistry[t].evaluationFn()}setFlags(t){this.flags=Object.assign({},t)}reset(){this.flags={},this.urlFlags={},this.populateURLFlags()}populateURLFlags(){if(typeof this.global>"u"||typeof this.global.location>"u"||typeof this.global.location.search>"u")return;let t=this.getQueryParams(this.global.location.search);wu in t&&t[wu].split(",").forEach(o=>{let[n,s]=o.split(":");this.urlFlags[n]=TN(n,s)})}};function NN(r){let t={};return r.replace(/[?&]([^=?&]+)(?:=([^&]*))?/g,(e,...o)=>(wN(t,o[0],o[1]),o.join("="))),t}function wN(r,t,e){r[decodeURIComponent(t)]=decodeURIComponent(e||"")}function TN(r,t){let e=t.toLowerCase();return e==="true"||e==="false"?e==="true":"".concat(+e)===e?+e:t}function rt(){return dc}var dc=null;function Tu(r){dc=r}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var hc;function gc(){if(hc==null){let r;if(typeof window<"u")r=window;else if(typeof global<"u")r=global;else if(typeof process<"u")r=process;else if(typeof self<"u")r=self;else throw new Error("Could not find a global object");hc=r}return hc}function SN(){let r=gc();return r._tfGlobals==null&&(r._tfGlobals=new Map),r._tfGlobals}function cn(r,t){let e=SN();if(e.has(r))return e.get(r);{let o=t();return e.set(r,o),e.get(r)}}var ln="Acos",un="Acosh";var Bs="AddN";var Vs="ArgMax",zs="ArgMin",mn="Asin",fn="Asinh",dn="Atan",hn="Atanh",gn="Atan2",Ls="AvgPool",Su="AvgPoolGrad",Gs="AvgPool3D",Iu="AvgPool3DGrad",Ws="BatchMatMul",qs="BatchToSpaceND",Hs="Bincount",yn="BitwiseAnd";var Us="BroadcastArgs",$o="Cast",xn="Ceil",bn="ClipByValue",Ks="Complex",js="ComplexAbs",Xs="Concat",Ys="Conv2D",Zs="Conv2DBackpropFilter",Js="Conv2DBackpropInput",Qs="Conv3D",ku="Conv3DBackpropFilterV2",ta="Conv3DBackpropInputV2";var Nn="Cosh",ea="Cumprod",ra="Cumsum",oa="CropAndResize",na="DenseBincount",sa="DepthToSpace",aa="DepthwiseConv2dNative",ia="DepthwiseConv2dNativeBackpropFilter",pa="DepthwiseConv2dNativeBackpropInput",ca="Diag",la="Dilation2D",yc="Dilation2DBackpropInput",xc="Dilation2DBackpropFilter",vu="Draw",wn="RealDiv",ua="Einsum";var Eu="EluGrad";var Tn="Equal";var ma="ExpandDims",Sn="Expm1";var fa="Fill",da="FlipLeftRight",In="Floor",kn="FloorDiv",ha="FusedBatchNorm",ga="GatherV2",ya="GatherNd",vn="Greater",En="GreaterEqual",Co="Identity",xa="IFFT",ba="Imag",An="IsFinite",$n="IsInf",Cn="IsNan",Na="LeakyRelu",Dn="Less",Fn="LessEqual",wa="LinSpace";var _n="Log1p",On="LogicalAnd",Rn="LogicalNot",Mn="LogicalOr";var Au="LRNGrad";var Pn="Maximum",Ta="MaxPool",$u="MaxPoolGrad",Sa="MaxPool3D",Cu="MaxPool3DGrad",Ia="MaxPoolWithArgmax",ka="Mean";var Bn="Minimum",va="MirrorPad";var Ea="Multinomial",Vn="Multiply";var zn="NotEqual",Aa="NonMaxSuppressionV3",$a="NonMaxSuppressionV4",Ca="NonMaxSuppressionV5",Da="OnesLike",Fa="OneHot",_a="Pack",Oa="PadV2";var Ra="Prelu",Ma="Prod",Pa="RaggedGather",Ba="RaggedRange",Va="RaggedTensorToTensor",za="Range",La="Real",Ln="Reciprocal",Gn="Relu",Ga="Reshape",Wa="ResizeNearestNeighbor",Du="ResizeNearestNeighborGrad",qa="ResizeBilinear",Fu="ResizeBilinearGrad",Wn="Relu6",Ha="Reverse",qn="Round",Hn="Rsqrt",Ua="ScatterNd",Ka="TensorScatterUpdate",ja="SearchSorted",Xa="Select",Un="Selu",Ya="Slice";var Kn="Sinh",jn="Sign",Xn="Sigmoid",Yn="Softplus",Zn="Sqrt";var Za="SpaceToBatchND",Ja="SplitV",Qa="Softmax",ti="SparseFillEmptyRows",ei="SparseReshape",ri="SparseSegmentMean",oi="SparseSegmentSum",ni="SparseToDense",Jn="SquaredDifference",_u="Square",Qn="StaticRegexReplace",si="StridedSlice",ai="StringNGrams",ii="StringSplit",pi="StringToHashBucketFast";var ts="Tanh",Do="Tile",ci="TopK",li="Transform",Fo="Transpose",ui="Unique",mi="Unpack",fi="UnsortedSegmentSum";var di="ZerosLike",es="Step";var hi="RotateWithOffset",rs="_FusedMatMul",os="FusedConv2D",ns="FusedDepthwiseConv2D";/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hr(...r){rt().getBool("IS_TEST")||rt().getBool("PROD")||console.warn(...r)}function IN(...r){rt().getBool("IS_TEST")||rt().getBool("PROD")||console.log(...r)}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var gi=cn("kernelRegistry",()=>new Map),kN=cn("gradRegistry",()=>new Map);function bc(r,t){let e=Mu(r,t);return gi.get(e)}function Nc(r){return kN.get(r)}function wc(r){let t=gi.entries(),e=[];for(;;){let{done:o,value:n}=t.next();if(o)break;let[s,a]=n,[i]=s.split("_");i===r&&e.push(a)}return e}function Ru(r){let{kernelName:t,backendName:e}=r,o=Mu(t,e);gi.has(o)&&hr("The kernel '".concat(t,"' for backend ")+"'".concat(e,"' is already registered")),gi.set(o,r)}function Mu(r,t){return"".concat(t,"_").concat(r)}var w={};Et(w,{arraysEqual:()=>we,arraysEqualWithNull:()=>pc,assert:()=>S,assertNonNegativeIntegerDimensions:()=>Dt,assertNonNull:()=>Ee,assertShapesMatch:()=>Pt,bytesFromStringArray:()=>fc,bytesPerElement:()=>Io,checkConversionForErrors:()=>uc,clamp:()=>So,computeStrides:()=>Ye,convertBackendValuesAndArrayBuffer:()=>hN,createScalarValue:()=>FN,createShuffledIndices:()=>uN,decodeString:()=>Po,distSquared:()=>iN,encodeString:()=>Mo,fetch:()=>ON,fingerPrint64:()=>DN,flatten:()=>_r,getArrayFromDType:()=>Ps,getTypedArrayFromDType:()=>lc,hasEncodingLoss:()=>dN,hexToLong:()=>ss,indexToLoc:()=>xN,inferDtype:()=>Dr,inferFromImplicitShape:()=>fN,isBoolean:()=>xu,isFunction:()=>vo,isInt:()=>dr,isNumber:()=>bu,isPromise:()=>Jr,isScalarShape:()=>pN,isString:()=>ko,isTypedArray:()=>ne,isValidDtype:()=>mc,locToIndex:()=>yN,makeOnesTypedArray:()=>an,makeZerosNestedTypedArray:()=>gN,makeZerosTypedArray:()=>Ao,nearestDivisor:()=>Eo,nearestLargerEven:()=>nN,now:()=>oo,parseAxisParam:()=>Cr,randUniform:()=>aN,repeatedTry:()=>mN,rightPad:()=>Zr,shuffle:()=>yu,shuffleCombo:()=>oN,sizeFromShape:()=>ut,sizeToSquarishShape:()=>lN,squeezeShape:()=>cc,sum:()=>sN,swap:()=>Ms,tanh:()=>cN,toNestedArray:()=>Yr,toTypedArray:()=>Ro});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yi(r){return r instanceof Float32Array||r instanceof Int32Array||r instanceof Uint8Array||r instanceof Uint8ClampedArray}var kc=ic(Ku());/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ro=kc.default||kc;function ss(r){return ro.fromString(r,!0,16)}var Xu=ss("c3a5c85c97cb3127"),eo=ss("b492b66fbe98f273"),ae=ss("9ae16a3b2f90404f");function Ic(r){return r.xor(r.shru(47))}function Yu(r,t,e){let o=r.slice(t,t+e);return ro.fromBytes(Array.from(o),!0,!0)}function Ft(r,t){return Yu(r,t,8)}function ju(r,t){return Yu(r,t,4)}function Xt(r,t){return t===0?r:r.shru(t).or(r.shl(64-t))}function Fr(r,t,e=ss("9ddfea08eb382d69")){let o=r.xor(t).mul(e);o=o.xor(o.shru(47));let n=t.xor(o).mul(e);return n=n.xor(n.shru(47)),n=n.mul(e),n}function EN(r,t,e,o,n,s){n=n.add(r),s=Xt(s.add(n).add(o),21);let a=n;return n=n.add(t),n=n.add(e),s=s.add(Xt(n,44)),[n.add(o),s.add(a)]}function bi(r,t,e,o){return EN(Ft(r,t),Ft(r,t+8),Ft(r,t+16),Ft(r,t+24),e,o)}function AN(r,t=r.length){if(t>=8){let e=ae.add(t*2),o=Ft(r,0).add(ae),n=Ft(r,t-8),s=Xt(n,37).mul(e).add(o),a=Xt(o,25).add(n).mul(e);return Fr(s,a,e)}if(t>=4){let e=ae.add(t*2),o=ju(r,0);return Fr(o.shl(3).add(t),ju(r,t-4),e)}if(t>0){let e=r[0],o=r[t>>1],n=r[t-1],s=e+(o<<8),a=t+(n<<2);return Ic(ae.mul(s).xor(Xu.mul(a))).mul(ae)}return ae}function $N(r,t=r.length){let e=ae.add(t*2),o=Ft(r,0).mul(eo),n=Ft(r,8),s=Ft(r,t-8).mul(e),a=Ft(r,t-16).mul(ae);return Fr(Xt(o.add(n),43).add(Xt(s,30)).add(a),o.add(Xt(n.add(ae),18)).add(s),e)}function CN(r,t=r.length){let e=ae.add(t*2),o=Ft(r,0).mul(ae),n=Ft(r,8),s=Ft(r,t-8).mul(e),a=Ft(r,t-16).mul(ae),i=Xt(o.add(n),43).add(Xt(s,30)).add(a),p=Fr(i,o.add(Xt(n.add(ae),18)).add(s),e),c=Ft(r,16).mul(e),l=Ft(r,24),u=i.add(Ft(r,t-32)).mul(e),m=p.add(Ft(r,t-24)).mul(e);return Fr(Xt(c.add(l),43).add(Xt(u,30)).add(m),c.add(Xt(l.add(o),18)).add(u),e)}function DN(r,t=r.length){let e=ro.fromNumber(81,!0);if(t<=32)return t<=16?AN(r,t):$N(r,t);if(t<=64)return CN(r,t);let o=e,n=e.mul(eo).add(113),s=Ic(n.mul(ae).add(113)).mul(ae),a=[ro.UZERO,ro.UZERO],i=[ro.UZERO,ro.UZERO];o=o.mul(ae).add(Ft(r,0));let p=0,c=(t-1>>6)*64,l=c+(t-1&63)-63;do o=Xt(o.add(n).add(a[0]).add(Ft(r,p+8)),37).mul(eo),n=Xt(n.add(a[1]).add(Ft(r,p+48)),42).mul(eo),o=o.xor(i[1]),n=n.add(a[0]).add(Ft(r,p+40)),s=Xt(s.add(i[0]),33).mul(eo),a=bi(r,p,a[1].mul(eo),o.add(i[0])),i=bi(r,p+32,s.add(i[1]),n.add(Ft(r,p+16))),[s,o]=[o,s],p+=64;while(p!==c);let u=eo.add(s.and(255).shl(1));return p=l,i[0]=i[0].add(t-1&63),a[0]=a[0].add(i[0]),i[0]=i[0].add(a[0]),o=Xt(o.add(n).add(a[0]).add(Ft(r,p+8)),37).mul(u),n=Xt(n.add(a[1]).add(Ft(r,p+48)),42).mul(u),o=o.xor(i[1].mul(9)),n=n.add(a[0].mul(9).add(Ft(r,p+40))),s=Xt(s.add(i[0]),33).mul(u),a=bi(r,p,a[1].mul(u),o.add(i[0])),i=bi(r,p+32,s.add(i[1]),n.add(Ft(r,p+16))),[s,o]=[o,s],Fr(Fr(a[0],i[0],u).add(Ic(n).mul(Xu)).add(s),Fr(a[1],i[1],u).add(o),u)}/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function FN(r,t){return t==="string"?Mo(r):Ro([r],t)}function _N(r,t){return r instanceof Float32Array&&t==="float32"||r instanceof Int32Array&&t==="int32"||r instanceof Uint8Array&&t==="bool"}function Ro(r,t){if(t==="string")throw new Error("Cannot convert a string[] to a TypedArray");if(Array.isArray(r)&&(r=_r(r)),rt().getBool("DEBUG")&&uc(r,t),_N(r,t))return r;if(t==null||t==="float32"||t==="complex64")return new Float32Array(r);if(t==="int32")return new Int32Array(r);if(t==="bool"){let e=new Uint8Array(r.length);for(let o=0;o<e.length;++o)Math.round(r[o])!==0&&(e[o]=1);return e}else throw new Error("Unknown data type ".concat(t))}function oo(){return rt().platform.now()}function ON(r,t){return rt().platform.fetch(r,t)}function Mo(r,t="utf-8"){return t=t||"utf-8",rt().platform.encode(r,t)}function Po(r,t="utf-8"){return t=t||"utf-8",rt().platform.decode(r,t)}function ne(r){return rt().platform.isTypedArray!=null?rt().platform.isTypedArray(r):yi(r)}function _r(r,t=[],e=!1){if(t==null&&(t=[]),typeof r=="boolean"||typeof r=="number"||typeof r=="string"||Jr(r)||r==null||ne(r)&&e)t.push(r);else if(Array.isArray(r)||ne(r))for(let o=0;o<r.length;++o)_r(r[o],t,e);else{let o=-1;for(let n of Object.keys(r))/^([1-9]+[0-9]*|0)$/.test(n)&&(o=Math.max(o,Number(n)));for(let n=0;n<=o;n++)_r(r[n],t,e)}return t}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ni=class{constructor(t,e){this.backendTimer=t,this.logger=e,e==null&&(this.logger=new vc)}profileKernel(t,e,o){let n,s=()=>{n=o()},a,i=oo();if(this.backendTimer.timerAvailable())a=this.backendTimer.time(s);else{s();for(let c of n)c.dataSync();a=Promise.resolve({kernelMs:oo()-i})}if(rt().getBool("CHECK_COMPUTATION_FOR_ERRORS"))for(let c=0;c<n.length;c++){let l=n[c];l.data().then(u=>{RN(u,l.dtype,t)})}return{kernelName:t,outputs:n,inputs:e,timeMs:a.then(c=>c.kernelMs),extraInfo:a.then(c=>c.getExtraProfileInfo!=null?c.getExtraProfileInfo():"")}}logKernelProfile(t){let{kernelName:e,outputs:o,timeMs:n,inputs:s,extraInfo:a}=t;o.forEach(i=>{Promise.all([i.data(),n,a]).then(p=>{this.logger.logKernelProfile(e,i,p[0],p[1],s,p[2])})})}};function RN(r,t,e){if(t!=="float32")return!1;for(let o=0;o<r.length;o++){let n=r[o];if(isNaN(n)||!isFinite(n))return console.warn("Found ".concat(n," in the result of '").concat(e,"'")),!0}return!1}var vc=class{logKernelProfile(t,e,o,n,s,a){let i=typeof n=="number"?Zr("".concat(n,"ms"),9):n.error,p=Zr(t,25),c=e.rank,l=e.size,u=Zr(e.shape.toString(),14),m="";for(let f in s){let h=s[f];if(h!=null){let x=h.shape||e.shape,d=x.length;m+="".concat(f,": ").concat(d,"D ").concat(d>0?x:""," ")}}console.log("%c".concat(p,"	%c").concat(i,"	%c").concat(c,"D ").concat(u,"	%c").concat(l,"	%c").concat(m,"	%c").concat(a),"font-weight:bold","color:red","color:blue","color: orange","color: green","color: steelblue")}};/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Zu(r,t,e){let o={},n={};for(let p=0;p<t.length;p++)o[t[p].id]=!0;for(let p=0;p<r.length;p++){let c=r[p],l=c.inputs;for(let u in l){let m=l[u],f=!1;for(let h=0;h<t.length;h++)if(o[m.id]){c.outputs.forEach(x=>o[x.id]=!0),f=!0,n[c.id]=!0;break}if(f)break}}let s={};s[e.id]=!0;let a={};for(let p=r.length-1;p>=0;p--){let c=r[p],l=c.inputs;for(let u=0;u<c.outputs.length;u++)if(s[c.outputs[u].id]){for(let m in l)s[l[m].id]=!0,a[c.id]=!0;break}}let i=[];for(let p=0;p<r.length;p++){let c=r[p];if(n[c.id]&&a[c.id]){let l={};for(let m in c.inputs){let f=c.inputs[m];o[f.id]&&(l[m]=f)}let u=Object.assign({},c);u.inputs=l,u.outputs=c.outputs,i.push(u)}}return i}function Ju(r,t,e,o){for(let n=t.length-1;n>=0;n--){let s=t[n],a=[];if(s.outputs.forEach(p=>{let c=r[p.id];c!=null?a.push(c):a.push(null)}),s.gradient==null)throw new Error("Cannot compute gradient: gradient function not found "+"for ".concat(s.kernelName,"."));let i=s.gradient(a);for(let p in s.inputs){if(!(p in i))throw new Error("Cannot backprop through input ".concat(p,". ")+"Available gradients found: ".concat(Object.keys(i),"."));let c=e(()=>i[p]());if(c.dtype!=="float32")throw new Error("Error in gradient for op ".concat(s.kernelName,". The gradient of input ")+"".concat(p," must have 'float32' dtype, but has '").concat(c.dtype,"'"));let l=s.inputs[p];if(!we(c.shape,l.shape))throw new Error("Error in gradient for op ".concat(s.kernelName,". The gradient of input ")+"'".concat(p,"' has shape '").concat(c.shape,"', which does not match ")+"the shape of the input '".concat(l.shape,"'"));if(r[l.id]==null)r[l.id]=c;else{let u=r[l.id];r[l.id]=o(u,c),u.dispose()}}}}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Qu=20,as=3,Ec=7;function tm(r,t,e,o){let n=Ye(t),s=MN(r,t,e,n),a=t.length,i=wi(r,t,e,n,s),p=["Tensor"];return o&&(p.push("  dtype: ".concat(e)),p.push("  rank: ".concat(a)),p.push("  shape: [".concat(t,"]")),p.push("  values:")),p.push(i.map(c=>"    "+c).join("\n")),p.join("\n")}function MN(r,t,e,o){let n=ut(t),s=o[o.length-1],a=new Array(s).fill(0),i=t.length,p=e==="complex64"?ps(r):r;if(i>1)for(let c=0;c<n/s;c++){let l=c*s;for(let u=0;u<s;u++)a[u]=Math.max(a[u],is(p[l+u],0,e).length)}return a}function is(r,t,e){let o;return Array.isArray(r)?o="".concat(parseFloat(r[0].toFixed(Ec))," + ")+"".concat(parseFloat(r[1].toFixed(Ec)),"j"):ko(r)?o="'".concat(r,"'"):e==="bool"?o=em(r):o=parseFloat(r.toFixed(Ec)).toString(),Zr(o,t)}function em(r){return r===0?"false":"true"}function wi(r,t,e,o,n,s=!0){let a=e==="complex64"?2:1,i=t[0],p=t.length;if(p===0){if(e==="complex64"){let x=ps(r);return[is(x[0],0,e)]}return e==="bool"?[em(r[0])]:[r[0].toString()]}if(p===1){if(i>Qu){let d=as*a,b=Array.from(r.slice(0,d)),k=Array.from(r.slice((i-as)*a,i*a));return e==="complex64"&&(b=ps(b),k=ps(k)),["["+b.map((I,v)=>is(I,n[v],e)).join(", ")+", ..., "+k.map((I,v)=>is(I,n[i-as+v],e)).join(", ")+"]"]}return["["+(e==="complex64"?ps(r):Array.from(r)).map((d,b)=>is(d,n[b],e)).join(", ")+"]"]}let c=t.slice(1),l=o.slice(1),u=o[0]*a,m=[];if(i>Qu){for(let x=0;x<as;x++){let d=x*u,b=d+u;m.push(...wi(r.slice(d,b),c,e,l,n,!1))}m.push("...");for(let x=i-as;x<i;x++){let d=x*u,b=d+u;m.push(...wi(r.slice(d,b),c,e,l,n,x===i-1))}}else for(let x=0;x<i;x++){let d=x*u,b=d+u;m.push(...wi(r.slice(d,b),c,e,l,n,x===i-1))}let f=p===2?",":"";m[0]="["+(i>0?m[0]+f:"");for(let x=1;x<m.length-1;x++)m[x]=" "+m[x]+f;let h=",\n";for(let x=2;x<p;x++)h+="\n";return m[m.length-1]=" "+m[m.length-1]+"]"+(s?"":h),m}function ps(r){let t=[];for(let e=0;e<r.length;e+=2)t.push([r[e],r[e+1]]);return t}/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Nt=class{constructor(t,e,o){if(this.dtype=e,this.shape=t.slice(),this.size=ut(t),o!=null){let n=o.length;S(n===this.size,()=>"Length of values '".concat(n,"' does not match the size ")+"inferred by the shape '".concat(this.size,"'."))}if(e==="complex64")throw new Error("complex64 dtype TensorBuffers are not supported. Please create a TensorBuffer for the real and imaginary parts separately and call tf.complex(real, imag).");this.values=o||Ps(e,this.size),this.strides=Ye(t)}set(t,...e){e.length===0&&(e=[0]),S(e.length===this.rank,()=>"The number of provided coordinates (".concat(e.length,") must ")+"match the rank (".concat(this.rank,")"));let o=this.locToIndex(e);this.values[o]=t}get(...t){t.length===0&&(t=[0]);let e=0;for(let n of t){if(n<0||n>=this.shape[e]){let s="Requested out of range element at ".concat(t,". ")+"  Buffer shape=".concat(this.shape);throw new Error(s)}e++}let o=t[t.length-1];for(let n=0;n<t.length-1;++n)o+=this.strides[n]*t[n];return this.values[o]}locToIndex(t){if(this.rank===0)return 0;if(this.rank===1)return t[0];let e=t[t.length-1];for(let o=0;o<t.length-1;++o)e+=this.strides[o]*t[o];return e}indexToLoc(t){if(this.rank===0)return[];if(this.rank===1)return[t];let e=new Array(this.shape.length);for(let o=0;o<e.length-1;++o)e[o]=Math.floor(t/this.strides[o]),t-=e[o]*this.strides[o];return e[e.length-1]=t,e}get rank(){return this.shape.length}toTensor(){return He().makeTensor(this.values,this.shape,this.dtype)}},He=null,Bo=null,PN=null;function rm(r){He=r}function om(r){Bo=r}function nm(r){PN=r}var Bt=class{constructor(t,e,o,n){this.kept=!1,this.isDisposedInternal=!1,this.shape=t.slice(),this.dtype=e||"float32",this.size=ut(t),this.strides=Ye(t),this.dataId=o,this.id=n,this.rankType=this.rank<5?this.rank.toString():"higher"}get rank(){return this.shape.length}async buffer(){let t=await this.data();return Bo.buffer(this.shape,this.dtype,t)}bufferSync(){return Bo.buffer(this.shape,this.dtype,this.dataSync())}async array(){let t=await this.data();return Yr(this.shape,t,this.dtype==="complex64")}arraySync(){return Yr(this.shape,this.dataSync(),this.dtype==="complex64")}async data(){this.throwIfDisposed();let t=He().read(this.dataId);if(this.dtype==="string"){let e=await t;try{return e.map(o=>Po(o))}catch{throw new Error("Failed to decode the string bytes into utf-8. To get the original bytes, call tensor.bytes().")}}return t}dataToGPU(t){return this.throwIfDisposed(),He().readToGPU(this.dataId,t)}dataSync(){this.throwIfDisposed();let t=He().readSync(this.dataId);if(this.dtype==="string")try{return t.map(e=>Po(e))}catch{throw new Error("Failed to decode the string bytes into utf-8. To get the original bytes, call tensor.bytes().")}return t}async bytes(){this.throwIfDisposed();let t=await He().read(this.dataId);return this.dtype==="string"?t:new Uint8Array(t.buffer)}dispose(){this.isDisposed||(this.kerasMask&&this.kerasMask.dispose(),He().disposeTensor(this),this.isDisposedInternal=!0)}get isDisposed(){return this.isDisposedInternal}throwIfDisposed(){if(this.isDisposed)throw new Error("Tensor is disposed.")}print(t=!1){return Bo.print(this,t)}clone(){return this.throwIfDisposed(),Bo.clone(this)}toString(t=!1){let e=this.dataSync();return tm(e,this.shape,this.dtype,t)}cast(t){return this.throwIfDisposed(),Bo.cast(this,t)}variable(t=!0,e,o){return this.throwIfDisposed(),He().makeVariable(this,t,e,o)}};Object.defineProperty(Bt,Symbol.hasInstance,{value:r=>!!r&&r.data!=null&&r.dataSync!=null&&r.throwIfDisposed!=null});function Ac(){return cn("Tensor",()=>Bt)}Ac();var gr=class extends Bt{constructor(t,e,o,n){super(t.shape,t.dtype,t.dataId,n),this.trainable=e,this.name=o}assign(t){if(t.dtype!==this.dtype)throw new Error("dtype of the new value (".concat(t.dtype,") and ")+"previous value (".concat(this.dtype,") must match"));if(!we(t.shape,this.shape))throw new Error("shape of the new value (".concat(t.shape,") and ")+"previous value (".concat(this.shape,") must match"));He().disposeTensor(this),this.dataId=t.dataId,He().incRef(this,null)}dispose(){He().disposeVariable(this),this.isDisposedInternal=!0}};Object.defineProperty(gr,Symbol.hasInstance,{value:r=>r instanceof Bt&&r.assign!=null&&r.assign instanceof Function});/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var $c;(function(r){r.R0="R0",r.R1="R1",r.R2="R2",r.R3="R3",r.R4="R4",r.R5="R5",r.R6="R6"})($c||($c={}));var Cc;(function(r){r.float32="float32",r.int32="int32",r.bool="int32",r.complex64="complex64"})(Cc||(Cc={}));var Dc;(function(r){r.float32="float32",r.int32="int32",r.bool="bool",r.complex64="complex64"})(Dc||(Dc={}));var Fc;(function(r){r.float32="float32",r.int32="float32",r.bool="float32",r.complex64="complex64"})(Fc||(Fc={}));var _c;(function(r){r.float32="complex64",r.int32="complex64",r.bool="complex64",r.complex64="complex64"})(_c||(_c={}));var BN={float32:Fc,int32:Cc,bool:Dc,complex64:_c};function Ae(r,t){if(r==="string"||t==="string"){if(r==="string"&&t==="string")return"string";throw new Error("Can not upcast ".concat(r," with ").concat(t))}return BN[r][t]}function Ti(r){return r!=null&&typeof r=="object"&&"texture"in r&&r.texture instanceof WebGLTexture}function Si(r){return typeof GPUBuffer<"u"&&r!=null&&typeof r=="object"&&"buffer"in r&&r.buffer instanceof GPUBuffer}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lt(r,t){if(r.dtype===t.dtype)return[r,t];let e=Ae(r.dtype,t.dtype);return[r.cast(e),t.cast(e)]}function sm(r,t){S(r.dtype===t.dtype,()=>"The dtypes of the first(".concat(r.dtype,") and")+" second(".concat(t.dtype,") input must match"))}function Ii(r){let t=[];return am(r,t,new Set),t}function am(r,t,e){if(r==null)return;if(r instanceof Bt){t.push(r);return}if(!VN(r))return;let o=r;for(let n in o){let s=o[n];e.has(s)||(e.add(s),am(s,t,e))}}function VN(r){return Array.isArray(r)||typeof r=="object"}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Oc(r){return r.kernelName!=null}var ki=class{constructor(){this.registeredVariables={},this.nextTapeNodeId=0,this.numBytes=0,this.numTensors=0,this.numStringTensors=0,this.numDataBuffers=0,this.gradientDepth=0,this.kernelDepth=0,this.scopeStack=[],this.numDataMovesStack=[],this.nextScopeId=0,this.tensorInfo=new WeakMap,this.profiling=!1,this.activeProfile={newBytes:0,newTensors:0,peakBytes:0,kernels:[],result:null,get kernelNames(){return Array.from(new Set(this.kernels.map(t=>t.name)))}}}dispose(){for(let t in this.registeredVariables)this.registeredVariables[t].dispose()}},cs=class r{constructor(t){this.ENV=t,this.registry={},this.registryFactory={},this.pendingBackendInitId=0,this.state=new ki}async ready(){if(this.pendingBackendInit!=null)return this.pendingBackendInit.then(()=>{});if(this.backendInstance!=null)return;let t=this.getSortedBackends();for(let e=0;e<t.length;e++){let o=t[e];if(await this.initializeBackend(o).success){await this.setBackend(o);return}}throw new Error("Could not initialize any backends, all backend initializations failed.")}get backend(){if(this.pendingBackendInit!=null)throw new Error("Backend '".concat(this.backendName,"' has not yet been initialized. Make ")+"sure to await tf.ready() or await tf.setBackend() before calling other methods");if(this.backendInstance==null){let{name:t,asyncInit:e}=this.initializeBackendsAndReturnBest();if(e)throw new Error("The highest priority backend '".concat(t,"' has not yet been ")+"initialized. Make sure to await tf.ready() or await tf.setBackend() before calling other methods");this.setBackend(t)}return this.backendInstance}backendNames(){return Object.keys(this.registryFactory)}findBackend(t){if(!(t in this.registry))if(t in this.registryFactory){let{asyncInit:e}=this.initializeBackend(t);if(e)return null}else return null;return this.registry[t]}findBackendFactory(t){return t in this.registryFactory?this.registryFactory[t].factory:null}registerBackend(t,e,o=1){return t in this.registryFactory?(hr("".concat(t," backend was already registered. ")+"Reusing existing backend factory."),!1):(this.registryFactory[t]={factory:e,priority:o},!0)}async setBackend(t){if(this.registryFactory[t]==null)throw new Error("Backend name '".concat(t,"' not found in registry"));if(this.backendName=t,this.registry[t]==null){this.backendInstance=null;let{success:e,asyncInit:o}=this.initializeBackend(t);if(!(o?await e:e))return!1}return this.backendInstance=this.registry[t],this.setupRegisteredKernels(),this.profiler=new Ni(this.backendInstance),!0}setupRegisteredKernels(){wc(this.backendName).forEach(e=>{e.setupFunc!=null&&e.setupFunc(this.backendInstance)})}disposeRegisteredKernels(t){wc(t).forEach(o=>{o.disposeFunc!=null&&o.disposeFunc(this.registry[t])})}initializeBackend(t){let e=this.registryFactory[t];if(e==null)throw new Error("Cannot initialize backend ".concat(t,", no registration found."));try{let o=e.factory();if(o&&!(o instanceof Xr)&&typeof o.then=="function"){let n=++this.pendingBackendInitId,s=o.then(a=>n<this.pendingBackendInitId?!1:(this.registry[t]=a,this.pendingBackendInit=null,!0)).catch(a=>(n<this.pendingBackendInitId||(this.pendingBackendInit=null,hr("Initialization of backend ".concat(t," failed")),hr(a.stack||a.message)),!1));return this.pendingBackendInit=s,{success:s,asyncInit:!0}}else return this.registry[t]=o,{success:!0,asyncInit:!1}}catch(o){return hr("Initialization of backend ".concat(t," failed")),hr(o.stack||o.message),{success:!1,asyncInit:!1}}}removeBackend(t){if(!(t in this.registryFactory))throw new Error("".concat(t," backend not found in registry"));this.backendName===t&&this.pendingBackendInit!=null&&this.pendingBackendInitId++,t in this.registry&&(this.disposeRegisteredKernels(t),this.registry[t].dispose(),delete this.registry[t]),delete this.registryFactory[t],this.backendName===t&&(this.pendingBackendInit=null,this.backendName=null,this.backendInstance=null)}getSortedBackends(){if(Object.keys(this.registryFactory).length===0)throw new Error("No backend found in registry.");return Object.keys(this.registryFactory).sort((t,e)=>this.registryFactory[e].priority-this.registryFactory[t].priority)}initializeBackendsAndReturnBest(){let t=this.getSortedBackends();for(let e=0;e<t.length;e++){let o=t[e],{success:n,asyncInit:s}=this.initializeBackend(o);if(s||n)return{name:o,asyncInit:s}}throw new Error("Could not initialize any backends, all backend initializations failed.")}moveData(t,e){let o=this.state.tensorInfo.get(e),n=o.backend,s=this.readSync(e),a=n.refCount(e);n.disposeData(e,!0),o.backend=t,t.move(e,s,o.shape,o.dtype,a),this.shouldCheckForMemLeaks()&&this.state.numDataMovesStack[this.state.numDataMovesStack.length-1]++}tidy(t,e){let o=null;if(e==null){if(typeof t!="function")throw new Error("Please provide a function to tidy()");e=t}else{if(typeof t!="string"&&!(t instanceof String))throw new Error("When calling with two arguments, the first argument to tidy() must be a string");if(typeof e!="function")throw new Error("When calling with two arguments, the 2nd argument to tidy() must be a function");o=t}let n;return this.scopedRun(()=>this.startScope(o),()=>this.endScope(n),()=>(n=e(),n instanceof Promise&&console.error("Cannot return a Promise inside of tidy."),n))}scopedRun(t,e,o){t();try{let n=o();return e(),n}catch(n){throw e(),n}}nextTensorId(){return r.nextTensorId++}nextVariableId(){return r.nextVariableId++}clone(t){let e=T.runKernel(Co,{x:t}),o={x:t},n=a=>({x:()=>{let i="float32",p={x:a},c={dtype:i};return T.runKernel($o,p,c)}}),s=[];return this.addTapeNode(this.state.activeScope.name,o,[e],n,s,{}),e}runKernel(t,e,o){if(this.backendName==null&&this.backend,!(bc(t,this.backendName)!=null))throw new Error("Kernel '".concat(t,"' not registered for backend '").concat(this.backendName,"'"));return this.runKernelFunc({kernelName:t,inputs:e,attrs:o})}shouldCheckForMemLeaks(){return this.ENV.getBool("IS_TEST")}checkKernelForMemLeak(t,e,o){let n=this.backend.numDataIds(),s=0;o.forEach(p=>{s+=p.dtype==="complex64"?3:1});let a=this.state.numDataMovesStack[this.state.numDataMovesStack.length-1],i=n-e-s-a;if(i>0)throw new Error("Backend '".concat(this.backendName,"' has an internal memory leak ")+"(".concat(i," data ids) after running '").concat(t,"'"))}runKernelFunc(t){let e,o=[],n=this.isTapeOn(),s=this.state.numBytes,a=this.state.numTensors;this.shouldCheckForMemLeaks()&&this.state.numDataMovesStack.push(0);let i;this.backendName==null&&this.backend;let p,c=Oc(t)?t.kernelName:this.state.activeScope!=null?this.state.activeScope.name:"";if(Oc(t)){let{kernelName:h,inputs:x,attrs:d}=t;this.backendName==null&&this.backend;let b=bc(h,this.backendName);S(b!=null,()=>"Cannot find registered kernel '".concat(h,"' for backend '").concat(this.backendName,"'")),i=()=>{let k=this.backend.numDataIds();p=b.kernelFunc({inputs:x,attrs:d,backend:this.backend});let I=Array.isArray(p)?p:[p];this.shouldCheckForMemLeaks()&&this.checkKernelForMemLeak(h,k,I);let v=I.map(E=>E.rank!=null?E:this.makeTensorFromTensorInfo(E));if(n){let E=this.getTensorsForGradient(h,x,v);o=this.saveTensorsForBackwardMode(E)}return v}}else{let{forwardFunc:h}=t,x=d=>{n&&(o=d.map(b=>this.keep(this.clone(b))))};i=()=>{let d=this.backend.numDataIds();p=this.tidy(()=>h(this.backend,x));let b=Array.isArray(p)?p:[p];return this.shouldCheckForMemLeaks()&&this.checkKernelForMemLeak(c,d,b),b}}let{inputs:l,attrs:u}=t,m=Oc(t)?null:t.backwardsFunc,f;return this.scopedRun(()=>this.state.kernelDepth++,()=>this.state.kernelDepth--,()=>{!this.ENV.getBool("DEBUG")&&!this.state.profiling?e=i():(f=this.profiler.profileKernel(c,l,()=>i()),this.ENV.getBool("DEBUG")&&this.profiler.logKernelProfile(f),e=f.outputs)}),n&&this.addTapeNode(c,l,e,m,o,u),this.state.profiling&&this.state.activeProfile.kernels.push({name:c,bytesAdded:this.state.numBytes-s,totalBytesSnapshot:this.state.numBytes,tensorsAdded:this.state.numTensors-a,totalTensorsSnapshot:this.state.numTensors,inputShapes:Object.keys(l).map(h=>l[h]!=null?l[h].shape:null),outputShapes:e.map(h=>h.shape),kernelTimeMs:f.timeMs,extraInfo:f.extraInfo}),Array.isArray(p)?e:e[0]}saveTensorsForBackwardMode(t){return t.map(o=>this.keep(this.clone(o)))}getTensorsForGradient(t,e,o){let n=Nc(t);if(n!=null){let s=n.inputsToSave||[],a=n.outputsToSave||[],i;n.saveAllInputs?(S(Array.isArray(e),()=>"saveAllInputs is true, expected inputs to be an array."),i=Object.keys(e).map(c=>e[c])):i=s.map(c=>e[c]);let p=o.filter((c,l)=>a[l]);return i.concat(p)}return[]}makeTensor(t,e,o,n){if(t==null)throw new Error("Values passed to engine.makeTensor() are null");o=o||"float32",n=n||this.backend;let s=t;o==="string"&&ko(t[0])&&(s=t.map(p=>Mo(p)));let a=n.write(s,e,o),i=new Bt(e,o,a,this.nextTensorId());if(this.trackTensor(i,n),o==="string"){let p=this.state.tensorInfo.get(a),c=fc(s);this.state.numBytes+=c-p.bytes,p.bytes=c}return i}makeTensorFromDataId(t,e,o,n){o=o||"float32";let s={dataId:t,shape:e,dtype:o};return this.makeTensorFromTensorInfo(s,n)}makeTensorFromTensorInfo(t,e){let{dataId:o,shape:n,dtype:s}=t,a=new Bt(n,s,o,this.nextTensorId());return this.trackTensor(a,e),a}makeVariable(t,e=!0,o,n){o=o||this.nextVariableId().toString(),n!=null&&n!==t.dtype&&(t=t.cast(n));let s=new gr(t,e,o,this.nextTensorId());if(this.state.registeredVariables[s.name]!=null)throw new Error("Variable with name ".concat(s.name," was already registered"));return this.state.registeredVariables[s.name]=s,this.incRef(s,this.backend),s}trackTensor(t,e){this.state.numTensors++,t.dtype==="string"&&this.state.numStringTensors++;let o=0;t.dtype!=="complex64"&&t.dtype!=="string"&&(o=t.size*Io(t.dtype)),this.state.numBytes+=o,this.state.tensorInfo.has(t.dataId)||(this.state.numDataBuffers++,this.state.tensorInfo.set(t.dataId,{backend:e||this.backend,dtype:t.dtype,shape:t.shape,bytes:o})),t instanceof gr||this.track(t)}incRef(t,e){this.trackTensor(t,e),this.backend.incRef(t.dataId)}removeDataId(t,e){this.state.tensorInfo.has(t)&&this.state.tensorInfo.get(t).backend===e&&(this.state.tensorInfo.delete(t),this.state.numDataBuffers--)}disposeTensor(t){if(!this.state.tensorInfo.has(t.dataId))return;let e=this.state.tensorInfo.get(t.dataId);if(this.state.numTensors--,t.dtype==="string"&&(this.state.numStringTensors--,this.state.numBytes-=e.bytes),t.dtype!=="complex64"&&t.dtype!=="string"){let o=t.size*Io(t.dtype);this.state.numBytes-=o}e.backend.disposeData(t.dataId)&&this.removeDataId(t.dataId,e.backend)}disposeVariables(){for(let t in this.state.registeredVariables){let e=this.state.registeredVariables[t];this.disposeVariable(e)}}disposeVariable(t){this.disposeTensor(t),this.state.registeredVariables[t.name]!=null&&delete this.state.registeredVariables[t.name]}memory(){let t=this.backend.memory();return t.numTensors=this.state.numTensors,t.numDataBuffers=this.state.numDataBuffers,t.numBytes=this.state.numBytes,this.state.numStringTensors>0&&(t.unreliable=!0,t.reasons==null&&(t.reasons=[]),t.reasons.push("Memory usage by string tensors is approximate (2 bytes per character)")),t}async profile(t){this.state.profiling=!0;let e=this.state.numBytes,o=this.state.numTensors;this.state.activeProfile.kernels=[],this.state.activeProfile.result=await t(),this.state.profiling=!1,this.state.activeProfile.peakBytes=Math.max(...this.state.activeProfile.kernels.map(n=>n.totalBytesSnapshot)),this.state.activeProfile.newBytes=this.state.numBytes-e,this.state.activeProfile.newTensors=this.state.numTensors-o;for(let n of this.state.activeProfile.kernels)n.kernelTimeMs=await n.kernelTimeMs,n.extraInfo=await n.extraInfo;return this.state.activeProfile}isTapeOn(){return this.state.gradientDepth>0&&this.state.kernelDepth===0}addTapeNode(t,e,o,n,s,a){let i={id:this.state.nextTapeNodeId++,kernelName:t,inputs:e,outputs:o,saved:s},p=Nc(t);p!=null&&(n=p.gradFunc),n!=null&&(i.gradient=c=>(c=c.map((l,u)=>{if(l==null){let m=o[u],f=Ao(m.size,m.dtype);return this.makeTensor(f,m.shape,m.dtype)}return l}),n(c.length>1?c:c[0],s,a))),this.state.activeTape.push(i)}keep(t){return t.kept=!0,t}startTape(){this.state.gradientDepth===0&&(this.state.activeTape=[]),this.state.gradientDepth++}endTape(){this.state.gradientDepth--}startScope(t){let e={track:[],name:"unnamed scope",id:this.state.nextScopeId++};t&&(e.name=t),this.state.scopeStack.push(e),this.state.activeScope=e}endScope(t){let e=Ii(t),o=new Set(e.map(s=>s.id));for(let s=0;s<this.state.activeScope.track.length;s++){let a=this.state.activeScope.track[s];!a.kept&&!o.has(a.id)&&a.dispose()}let n=this.state.scopeStack.pop();this.state.activeScope=this.state.scopeStack.length===0?null:this.state.scopeStack[this.state.scopeStack.length-1],e.forEach(s=>{!s.kept&&s.scopeId===n.id&&this.track(s)})}gradients(t,e,o,n=!1){if(S(e.length>0,()=>"gradients() received an empty list of xs."),o!=null&&o.dtype!=="float32")throw new Error("dy must have 'float32' dtype, but has '".concat(o.dtype,"'"));let s=this.scopedRun(()=>this.startTape(),()=>this.endTape(),()=>this.tidy("forward",t));S(s instanceof Bt,()=>"The result y returned by f() must be a tensor.");let a=Zu(this.state.activeTape,e,s);if(!n&&a.length===0&&e.length>0)throw new Error("Cannot compute gradient of y=f(x) with respect to x. Make sure that the f you passed encloses all operations that lead from x to y.");return this.tidy("backward",()=>{let i={};i[s.id]=o??zN(s.shape),Ju(i,a,c=>this.tidy(c),LN);let p=e.map(c=>i[c.id]);return this.state.gradientDepth===0&&(this.state.activeTape.forEach(c=>{for(let l of c.saved)l.dispose()}),this.state.activeTape=null),{value:s,grads:p}})}customGrad(t){return S(vo(t),()=>"The f passed in customGrad(f) must be a function."),(...e)=>{S(e.every(i=>i instanceof Bt),()=>"The args passed in customGrad(f)(x1, x2,...) must all be tensors");let o,n={};e.forEach((i,p)=>{n[p]=i});let s=(i,p)=>(o=t(...e,p),S(o.value instanceof Bt,()=>"The function f passed in customGrad(f) must return an object where `obj.value` is a tensor"),S(vo(o.gradFunc),()=>"The function f passed in customGrad(f) must return an object where `obj.gradFunc` is a function."),o.value),a=(i,p)=>{let c=o.gradFunc(i,p),l=Array.isArray(c)?c:[c];S(l.length===e.length,()=>"The function f passed in customGrad(f) must return an object where `obj.gradFunc` is a function that returns the same number of tensors as inputs passed to f(...)."),S(l.every(m=>m instanceof Bt),()=>"The function f passed in customGrad(f) must return an object where `obj.gradFunc` is a function that returns a list of only tensors.");let u={};return l.forEach((m,f)=>{u[f]=()=>m}),u};return this.runKernelFunc({forwardFunc:s,backwardsFunc:a,inputs:n})}}readSync(t){return this.state.tensorInfo.get(t).backend.readSync(t)}read(t){return this.state.tensorInfo.get(t).backend.read(t)}readToGPU(t,e){return this.state.tensorInfo.get(t).backend.readToGPU(t,e)}async time(t){let e=oo(),o=await this.backend.time(t);return o.wallMs=oo()-e,o}track(t){return this.state.activeScope!=null&&(t.scopeId=this.state.activeScope.id,this.state.activeScope.track.push(t)),t}get registeredVariables(){return this.state.registeredVariables}reset(){this.pendingBackendInitId++,this.state.dispose(),this.ENV.reset(),this.state=new ki;for(let t in this.registry)this.disposeRegisteredKernels(t),this.registry[t].dispose(),delete this.registry[t];this.backendName=null,this.backendInstance=null,this.pendingBackendInit=null}};cs.nextTensorId=0;cs.nextVariableId=0;function zN(r){let t=an(ut(r),"float32");return T.makeTensor(t,r,"float32")}function Rc(){let r=gc();if(r._tfengine==null){let t=new pn(r);r._tfengine=new cs(t)}return Tu(r._tfengine.ENV),rm(()=>r._tfengine),r._tfengine}var T=Rc();function LN(r,t){let e={a:r,b:t};return T.runKernel("Add",e)}/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function im(){return typeof window<"u"&&window.document!=null||typeof WorkerGlobalScope<"u"}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ue=rt();ue.registerFlag("DEBUG",()=>!1,r=>{r&&console.warn("Debugging mode is ON. The output of every math call will be downloaded to CPU and checked for NaNs. This significantly impacts performance.")});ue.registerFlag("IS_BROWSER",()=>im());ue.registerFlag("IS_NODE",()=>typeof process<"u"&&typeof process.versions<"u"&&typeof process.versions.node<"u");ue.registerFlag("IS_CHROME",()=>typeof navigator<"u"&&navigator!=null&&navigator.userAgent!=null&&/Chrome/.test(navigator.userAgent)&&/Google Inc/.test(navigator.vendor));ue.registerFlag("IS_SAFARI",()=>typeof navigator<"u"&&navigator!=null&&navigator.userAgent!=null&&/Safari/.test(navigator.userAgent)&&/Apple/.test(navigator.vendor));ue.registerFlag("PROD",()=>!1);ue.registerFlag("TENSORLIKE_CHECK_SHAPE_CONSISTENCY",()=>ue.getBool("DEBUG"));ue.registerFlag("DEPRECATION_WARNINGS_ENABLED",()=>!0);ue.registerFlag("IS_TEST",()=>!1);ue.registerFlag("CHECK_COMPUTATION_FOR_ERRORS",()=>ue.getBool("DEBUG"));ue.registerFlag("WRAP_TO_IMAGEBITMAP",()=>!1);ue.registerFlag("CANVAS2D_WILL_READ_FREQUENTLY_FOR_GPU",()=>!1);ue.registerFlag("USE_SETTIMEOUTCUSTOM",()=>!1);/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function me(r,t){let e=r;if(ne(r))return t==="string"?[]:[r.length];if(Ti(r)){let n=r.channels||"RGBA";return[r.height,r.width*n.length]}else if(Si(r))return[r.buffer.size/(t==null?4:Io(t))];if(!Array.isArray(r))return[];let o=[];for(;Array.isArray(e)||ne(e)&&t!=="string";)o.push(e.length),e=e[0];return Array.isArray(r)&&rt().getBool("TENSORLIKE_CHECK_SHAPE_CONSISTENCY")&&cm(r,o,[]),o}function cm(r,t,e){if(e=e||[],!Array.isArray(r)&&!ne(r)){S(t.length===0,()=>"Element arr[".concat(e.join("]["),"] is a primitive, ")+"but should be an array/TypedArray of ".concat(t[0]," elements"));return}S(t.length>0,()=>"Element arr[".concat(e.join("]["),"] should be a primitive, ")+"but is an array of ".concat(r.length," elements")),S(r.length===t[0],()=>"Element arr[".concat(e.join("]["),"] should have ").concat(t[0]," ")+"elements, but has ".concat(r.length," elements"));let o=t.slice(1);for(let n=0;n<r.length;++n)cm(r[n],o,e.concat(n))}function pm(r,t,e,o){if(r!=="string_or_numeric"){if(r==null)throw new Error("Expected dtype cannot be null.");if(r!=="numeric"&&r!==t||r==="numeric"&&t==="string")throw new Error("Argument '".concat(e,"' passed to '").concat(o,"' must ")+"be ".concat(r," tensor, but got ").concat(t," tensor"))}}function y(r,t,e,o="numeric"){if(r instanceof Ac())return pm(o,r.dtype,t,e),r;let n=Dr(r);if(n!=="string"&&["bool","int32","float32"].indexOf(o)>=0&&(n=o),pm(o,n,t,e),r==null||!ne(r)&&!Array.isArray(r)&&typeof r!="number"&&typeof r!="boolean"&&typeof r!="string"){let p=r==null?"null":r.constructor.name;throw new Error("Argument '".concat(t,"' passed to '").concat(e,"' must be a ")+"Tensor or TensorLike, but got '".concat(p,"'"))}let s=me(r,n);!ne(r)&&!Array.isArray(r)&&(r=[r]);let i=n!=="string"?Ro(r,n):_r(r,[],!0);return T.makeTensor(i,s,n)}function no(r,t,e,o="numeric"){if(!Array.isArray(r))throw new Error("Argument ".concat(t," passed to ").concat(e," must be a ")+"`Tensor[]` or `TensorLike[]`");return r.map((s,a)=>y(s,"".concat(t,"[").concat(a,"]"),e,o))}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Mc="__op";function N(r){let t=Object.keys(r);if(t.length!==1)throw new Error("Please provide an object with a single key (operation name) mapping to a function. Got an object with "+"".concat(t.length," keys."));let e=t[0],o=r[e];e.endsWith("_")&&(e=e.substring(0,e.length-1)),e=e+Mc;let n=(...s)=>{T.startScope(e);try{let a=o(...s);return Jr(a)&&console.error("Cannot return a Promise inside of tidy."),T.endScope(a),a}catch(a){throw T.endScope(null),a}};return Object.defineProperty(n,"name",{value:e,configurable:!0}),n}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function WN(r,t){let e=y(r,"real","complex"),o=y(t,"imag","complex");Pt(e.shape,o.shape,"real and imag shapes, ".concat(e.shape," and ").concat(o.shape,", ")+"must match in call to tf.complex().");let n={real:e,imag:o};return T.runKernel(Ks,n)}var fe=N({complex_:WN});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ie(r,t,e,o){if(o==null)o=Dr(r);else if(o==="complex64")throw new Error("Cannot construct a complex64 tensor directly. Please use tf.complex(real, imag).");if(Si(r)||Ti(r)){if(o!=="float32"&&o!=="int32")throw new Error("Creating tensor from GPU data only supports "+"'float32'|'int32' dtype, while the dtype is ".concat(o,"."));return T.backend.createTensorFromGPUData(r,t||e,o)}if(!ne(r)&&!Array.isArray(r)&&typeof r!="number"&&typeof r!="boolean"&&typeof r!="string")throw new Error("values passed to tensor(values) must be a number/boolean/string or an array of numbers/booleans/strings, or a TypedArray");if(t!=null){Dt(t);let n=ut(t),s=ut(e);S(n===s,()=>"Based on the provided shape, [".concat(t,"], the tensor should have ")+"".concat(n," values but has ").concat(s));for(let a=0;a<e.length;++a){let i=e[a],p=a===e.length-1?i!==ut(t.slice(a)):!0;S(e[a]===t[a]||!p,()=>"Error creating a new Tensor. Inferred shape "+"(".concat(e,") does not match the provided ")+"shape (".concat(t,"). "))}}return!ne(r)&&!Array.isArray(r)&&(r=[r]),t=t||e,r=o!=="string"?Ro(r,o):_r(r,[],!0),T.makeTensor(r,t,o)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function pe(r,t,e){let o=me(r,e);return ie(r,t,o,e)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var yr={float32:4,float16:2,int32:4,uint16:2,uint8:1,bool:1,complex64:8};var te=class r{static join(t){return new r(t).slice()}constructor(t){if(this.shards=[],this.previousShardIndex=0,t==null||(t instanceof Array||(t=[t]),t=t.map(o=>ne(o)?o.buffer:o),t.length===0))return;this.bufferUniformSize=t[0].byteLength;let e=0;for(let o=0;o<t.length;o++){let n=t[o];o!==t.length-1&&n.byteLength!==this.bufferUniformSize&&(this.bufferUniformSize=void 0);let s=e+n.byteLength;this.shards.push({buffer:n,start:e,end:s}),e=s}this.shards.length===0&&(this.byteLength=0),this.byteLength=this.shards[this.shards.length-1].end}slice(t=0,e=this.byteLength){if(this.shards.length===0)return new ArrayBuffer(0);if(t=isNaN(Number(t))?0:t,e=isNaN(Number(e))?0:e,t=Math.max(0,t),e=Math.min(this.byteLength,e),e<=t)return new ArrayBuffer(0);let o=this.findShardForByte(t);if(o===-1)throw new Error("Could not find start shard for byte ".concat(t));let n=e-t,s=new ArrayBuffer(n),a=new Uint8Array(s),i=0;for(let p=o;p<this.shards.length;p++){let c=this.shards[p],u=t+i-c.start,m=i,h=Math.min(e,c.end)-c.start,x=new Uint8Array(c.buffer,u,h-u);if(a.set(x,m),i+=x.length,e<c.end)break}return s}findShardForByte(t){if(this.shards.length===0||t<0||t>=this.byteLength)return-1;if(this.bufferUniformSize!=null)return this.previousShardIndex=Math.floor(t/this.bufferUniformSize),this.previousShardIndex;function e(n){return t<n.start?-1:t>=n.end?1:0}if(e(this.shards[this.previousShardIndex])===0)return this.previousShardIndex;let o=qN(this.shards,e);return o===-1?-1:(this.previousShardIndex=o,this.previousShardIndex)}};function qN(r,t){let e=0,o=r.length;for(;e<=o;){let n=Math.floor((o-e)/2)+e,s=t(r[n]);if(s===0)return n;s<0?o=n:e=n+1}return-1}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function HN(r){rt().getBool("DEPRECATION_WARNINGS_ENABLED")&&console.warn(r+" You can disable deprecation warnings with tf.disableDeprecationWarnings().")}nm(HN);function Pc(){return T}function ct(r,t){return T.tidy(r,t)}function zt(r){Ii(r).forEach(e=>e.dispose())}function de(r){return T.keep(r)}function lm(r){return T.setBackend(r)}function um(){return T.backendName}function mm(r,t,e=1){return T.registerBackend(r,t,e)}function fm(){return T.backend}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Or=4;async function gm(r,t){let e=[],o=[],n=Array.isArray(r)?r.map(a=>a.name):Object.keys(r);for(let a=0;a<n.length;++a){let i=n[a],p=Array.isArray(r)?r[a].tensor:r[i];if(p.dtype!=="float32"&&p.dtype!=="int32"&&p.dtype!=="bool"&&p.dtype!=="string"&&p.dtype!=="complex64")throw new Error("Unsupported dtype in weight '".concat(i,"': ").concat(p.dtype));let c={name:i,shape:p.shape,dtype:p.dtype};if(p.dtype==="string"){let l=new Promise(async u=>{let m=await p.bytes(),f=m.reduce((d,b)=>d+b.length,0)+Or*m.length,h=new Uint8Array(f),x=0;for(let d=0;d<m.length;d++){let b=m[d],k=new Uint8Array(new Uint32Array([b.length]).buffer);h.set(k,x),x+=Or,h.set(b,x),x+=b.length}u(h)});o.push(l)}else o.push(p.data());t!=null&&(c.group=t),e.push(c)}let s=await Promise.all(o);return{data:jN(s),specs:e}}function vi(r,t){let e=new te(r),o={},n=0;for(let s of t){let a=UN(s,(i,p)=>e.slice(n+i,n+p));o[s.name]=ym(s,e.slice(n,n+a)),n+=a}return o}function UN(r,t){let e=ut(r.shape),o;if("quantization"in r){let n=r.quantization;o=yr[n.dtype]}else if(r.dtype==="string"){let n=0;for(let s=0;s<e;s++)n+=Or+new Uint32Array(t(n,n+Or))[0];return n}else o=yr[r.dtype];return e*o}async function KN(r,t){let e=ut(r.shape),o;if("quantization"in r){let n=r.quantization;o=yr[n.dtype]}else if(r.dtype==="string"){let n=0;for(let s=0;s<e;s++)n+=Or+new Uint32Array(await t(n,n+Or))[0];return n}else o=yr[r.dtype];return e*o}function ym(r,t){let e=r.name,o=r.dtype,n=r.shape,s=ut(n),a,i=0;if("quantization"in r){let p=r.quantization;if(p.dtype==="uint8"||p.dtype==="uint16"){if(!("min"in p&&"scale"in p))throw new Error("Weight ".concat(r.name," with quantization ").concat(p.dtype," ")+"doesn't have corresponding metadata min and scale.")}else if(p.dtype==="float16"){if(o!=="float32")throw new Error("Weight ".concat(r.name," is quantized with ").concat(p.dtype," ")+"which only supports weights of type float32 not ".concat(o,"."))}else throw new Error("Weight ".concat(r.name," has unknown ")+"quantization dtype ".concat(p.dtype,". ")+"Supported quantization dtypes are: 'uint8', 'uint16', and 'float16'.");let c=yr[p.dtype],l=p.dtype==="uint8"?new Uint8Array(t):new Uint16Array(t);if(o==="float32")if(p.dtype==="uint8"||p.dtype==="uint16"){a=new Float32Array(l.length);for(let u=0;u<l.length;u++){let m=l[u];a[u]=m*p.scale+p.min}}else if(p.dtype==="float16")a=JN()(l);else throw new Error("Unsupported quantization type ".concat(p.dtype," ")+"for weight type float32.");else if(o==="int32"){if(p.dtype!=="uint8"&&p.dtype!=="uint16")throw new Error("Unsupported quantization type ".concat(p.dtype," ")+"for weight type int32.");a=new Int32Array(l.length);for(let u=0;u<l.length;u++){let m=l[u];a[u]=Math.round(m*p.scale+p.min)}}else throw new Error("Unsupported dtype in weight '".concat(e,"': ").concat(o));i+=s*c}else if(o==="string"){let p=ut(r.shape);a=[];for(let c=0;c<p;c++){let l=new Uint32Array(t.slice(i,i+Or))[0];i+=Or;let u=new Uint8Array(t.slice(i,i+l));a.push(u),i+=l}}else{let p=yr[o];if(o==="float32")a=new Float32Array(t);else if(o==="int32")a=new Int32Array(t);else if(o==="bool")a=new Uint8Array(t);else if(o==="complex64"){a=new Float32Array(t);let c=new Float32Array(a.length/2),l=new Float32Array(a.length/2);for(let h=0;h<c.length;h++)c[h]=a[h*2],l[h]=a[h*2+1];let u=pe(c,n,"float32"),m=pe(l,n,"float32"),f=fe(u,m);return u.dispose(),m.dispose(),f}else throw new Error("Unsupported dtype in weight '".concat(e,"': ").concat(o));i+=s*p}return pe(a,n,o)}async function dm(r,t,e){let o=new Uint8Array(t);for(;o.byteLength<e;){let{done:n,value:s}=await r.read();if(n&&s==null){let i=e-o.byteLength;throw new Error("Reader is done but ".concat(i," bytes are still expected"))}let a=new Uint8Array(o.length+s.byteLength);a.set(o,0),a.set(new Uint8Array(s),o.length),o=a}return o.buffer}async function Ei(r,t){let e={},o=r.getReader(),n=new ArrayBuffer(0);for(let s of t){let a=await KN(s,async(c,l)=>(n=await dm(o,n,l),n.slice(c,l)));n=await dm(o,n,a);let i=n.slice(0,a);n=n.slice(a);let p=ym(s,i);if(e[s.name]=p,um()==="webgpu"){let c=fm();"uploadToGPU"in c&&ut(p.shape)>=rt().get("WEBGPU_CPU_HANDOFF_SIZE_THRESHOLD")&&c.uploadToGPU(p.dataId)}}return e}function jN(r){if(r===null)throw new Error("Invalid input value: ".concat(JSON.stringify(r)));let t=0,e=[];r.forEach(s=>{if(t+=s.byteLength,e.push(s.byteLength===s.buffer.byteLength?s:new s.constructor(s)),!(s instanceof Float32Array||s instanceof Int32Array||s instanceof Uint8Array))throw new Error("Unsupported TypedArray subtype: ".concat(s.constructor.name))});let o=new Uint8Array(t),n=0;return e.forEach(s=>{o.set(new Uint8Array(s.buffer),n),n+=s.byteLength}),o.buffer}var Bc=typeof Buffer<"u"&&(typeof Blob>"u"||typeof atob>"u"||typeof btoa>"u");function hm(r){return Bc?Buffer.byteLength(r,"utf8"):new Blob([r]).size}function xm(r){if(Bc)return Buffer.from(r).toString("base64");let t=new Uint8Array(r),e="";for(let o=0,n=t.length;o<n;o++)e+=String.fromCharCode(t[o]);return btoa(e)}function bm(r){if(Bc){let o=Buffer.from(r,"base64");return o.buffer.slice(o.byteOffset,o.byteOffset+o.byteLength)}let t=atob(r),e=new Uint8Array(t.length);for(let o=0;o<t.length;++o)e.set([t.charCodeAt(o)],o);return e.buffer}function Nm(r){return te.join(r)}function Vc(r){for(r=r.trim();r.endsWith("/");)r=r.slice(0,r.length-1);let e=r.split("/");return e[e.length-1]}function Ai(r,t){let e={modelTopology:r.modelTopology,format:r.format,generatedBy:r.generatedBy,convertedBy:r.convertedBy,weightsManifest:t};return r.signature!=null&&(e.signature=r.signature),r.userDefinedMetadata!=null&&(e.userDefinedMetadata=r.userDefinedMetadata),r.modelInitializer!=null&&(e.modelInitializer=r.modelInitializer),r.initializerSignature!=null&&(e.initializerSignature=r.initializerSignature),r.trainingConfig!=null&&(e.trainingConfig=r.trainingConfig),e}function zc(r,t,e){let o={modelTopology:r.modelTopology,format:r.format,generatedBy:r.generatedBy,convertedBy:r.convertedBy};if(r.trainingConfig!=null&&(o.trainingConfig=r.trainingConfig),r.weightsManifest!=null){if(!t)throw new Error("modelJSON has weightsManifest but weightSpecs is null");if(!e)throw new Error("modelJSON has weightsManifest but weightData is null");o.weightSpecs=t,o.weightData=e}return r.signature!=null&&(o.signature=r.signature),r.userDefinedMetadata!=null&&(o.userDefinedMetadata=r.userDefinedMetadata),r.modelInitializer!=null&&(o.modelInitializer=r.modelInitializer),r.initializerSignature!=null&&(o.initializerSignature=r.initializerSignature),o}async function Vo(r,t){let e,o;return r.weightsManifest!=null&&([e,o]=await t(r.weightsManifest)),zc(r,e,o)}function Ze(r){if(r.modelTopology instanceof ArrayBuffer)throw new Error("Expected JSON model topology, received ArrayBuffer.");return{dateSaved:new Date,modelTopologyType:"JSON",modelTopologyBytes:r.modelTopology==null?0:hm(JSON.stringify(r.modelTopology)),weightSpecsBytes:r.weightSpecs==null?0:hm(JSON.stringify(r.weightSpecs)),weightDataBytes:r.weightData==null?0:new te(r.weightData).byteLength}}function us(r){let t=[];for(let e of r)t.push(...e.weights);return t}function XN(){let r=e=>{let o=e<<13,n=0;for(;(o&8388608)===0;)n-=8388608,o<<=1;return o&=-8388609,n+=947912704,o|n},t=new Uint32Array(2048);t[0]=0;for(let e=1;e<1024;e++)t[e]=r(e);for(let e=1024;e<2048;e++)t[e]=939524096+(e-1024<<13);return t}function YN(){let r=new Uint32Array(64);r[0]=0,r[31]=1199570944,r[32]=2147483648,r[63]=3347054592;for(let t=1;t<31;t++)r[t]=t<<23;for(let t=33;t<63;t++)r[t]=2147483648+(t-32<<23);return r}function ZN(){let r=new Uint32Array(64);for(let t=0;t<64;t++)r[t]=1024;return r[0]=r[32]=0,r}function JN(){let r=XN(),t=YN(),e=ZN();return o=>{let n=new ArrayBuffer(4*o.length),s=new Uint32Array(n);for(let a=0;a<o.length;a++){let i=o[a],p=r[e[i>>10]+(i&1023)]+t[i>>10];s[a]=p}return new Float32Array(n)}}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Kt=class r{constructor(){this.saveRouters=[],this.loadRouters=[]}static getInstance(){return r.instance==null&&(r.instance=new r),r.instance}static registerSaveRouter(t){r.getInstance().saveRouters.push(t)}static registerLoadRouter(t){r.getInstance().loadRouters.push(t)}static getSaveHandlers(t){return r.getHandlers(t,"save")}static getLoadHandlers(t,e){return r.getHandlers(t,"load",e)}static getHandlers(t,e,o){let n=[];return(e==="load"?r.getInstance().loadRouters:r.getInstance().saveRouters).forEach(a=>{let i=a(t,o);i!==null&&n.push(i)}),n}},wm=r=>Kt.registerSaveRouter(r),Tm=r=>Kt.registerLoadRouter(r),Sm=r=>Kt.getSaveHandlers(r),Im=(r,t)=>Kt.getLoadHandlers(r,t);/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Lc="tensorflowjs",Gc=1,so="models_store",Rr="model_info_store";function km(){if(!rt().getBool("IS_BROWSER"))throw new Error("Failed to obtain IndexedDB factory because the current environmentis not a web browser.");let r=typeof window>"u"?self:window,t=r.indexedDB||r.mozIndexedDB||r.webkitIndexedDB||r.msIndexedDB||r.shimIndexedDB;if(t==null)throw new Error("The current browser does not appear to support IndexedDB.");return t}function Wc(r){let t=r.result;t.createObjectStore(so,{keyPath:"modelPath"}),t.createObjectStore(Rr,{keyPath:"modelPath"})}var Je=class{constructor(t){if(this.indexedDB=km(),t==null||!t)throw new Error("For IndexedDB, modelPath must not be null, undefined or empty.");this.modelPath=t}async save(t){if(t.modelTopology instanceof ArrayBuffer)throw new Error("BrowserLocalStorage.save() does not support saving model topology in binary formats yet.");return this.databaseAction(this.modelPath,t)}async load(){return this.databaseAction(this.modelPath)}databaseAction(t,e){return new Promise((o,n)=>{let s=this.indexedDB.open(Lc,Gc);s.onupgradeneeded=()=>Wc(s),s.onsuccess=()=>{let a=s.result;if(e==null){let i=a.transaction(so,"readonly"),c=i.objectStore(so).get(this.modelPath);c.onsuccess=()=>{if(c.result==null)return a.close(),n(new Error("Cannot find model with path '".concat(this.modelPath,"' ")+"in IndexedDB."));o(c.result.modelArtifacts)},c.onerror=l=>(a.close(),n(c.error)),i.oncomplete=()=>a.close()}else{e.weightData=te.join(e.weightData);let i=Ze(e),p=a.transaction(Rr,"readwrite"),c=p.objectStore(Rr),l;try{l=c.put({modelPath:this.modelPath,modelArtifactsInfo:i})}catch(m){return n(m)}let u;l.onsuccess=()=>{u=a.transaction(so,"readwrite");let m=u.objectStore(so),f;try{f=m.put({modelPath:this.modelPath,modelArtifacts:e,modelArtifactsInfo:i})}catch(h){return n(h)}f.onsuccess=()=>o({modelArtifactsInfo:i}),f.onerror=h=>{c=p.objectStore(Rr);let x=c.delete(this.modelPath);x.onsuccess=()=>(a.close(),n(f.error)),x.onerror=d=>(a.close(),n(f.error))}},l.onerror=m=>(a.close(),n(l.error)),p.oncomplete=()=>{u==null?a.close():u.oncomplete=()=>a.close()}}},s.onerror=a=>n(s.error)})}};Je.URL_SCHEME="indexeddb://";var vm=r=>rt().getBool("IS_BROWSER")&&!Array.isArray(r)&&r.startsWith(Je.URL_SCHEME)?QN(r.slice(Je.URL_SCHEME.length)):null;Kt.registerSaveRouter(vm);Kt.registerLoadRouter(vm);function QN(r){return new Je(r)}function tw(r){return r.startsWith(Je.URL_SCHEME)?r.slice(Je.URL_SCHEME.length):r}var $i=class{constructor(){this.indexedDB=km()}async listModels(){return new Promise((t,e)=>{let o=this.indexedDB.open(Lc,Gc);o.onupgradeneeded=()=>Wc(o),o.onsuccess=()=>{let n=o.result,s=n.transaction(Rr,"readonly"),i=s.objectStore(Rr).getAll();i.onsuccess=()=>{let p={};for(let c of i.result)p[c.modelPath]=c.modelArtifactsInfo;t(p)},i.onerror=p=>(n.close(),e(i.error)),s.oncomplete=()=>n.close()},o.onerror=n=>e(o.error)})}async removeModel(t){return t=tw(t),new Promise((e,o)=>{let n=this.indexedDB.open(Lc,Gc);n.onupgradeneeded=()=>Wc(n),n.onsuccess=()=>{let s=n.result,a=s.transaction(Rr,"readwrite"),i=a.objectStore(Rr),p=i.get(t),c;p.onsuccess=()=>{if(p.result==null)return s.close(),o(new Error("Cannot find model with path '".concat(t,"' ")+"in IndexedDB."));{let l=i.delete(t),u=()=>{c=s.transaction(so,"readwrite");let f=c.objectStore(so).delete(t);f.onsuccess=()=>e(p.result.modelArtifactsInfo),f.onerror=h=>o(p.error)};l.onsuccess=u,l.onerror=m=>(u(),s.close(),o(p.error))}},p.onerror=l=>(s.close(),o(p.error)),a.oncomplete=()=>{c==null?s.close():c.oncomplete=()=>s.close()}},n.onerror=s=>o(n.error)})}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var xr="/",zo="tensorflowjs_models",Em="info",ew="model_topology",rw="weight_specs",ow="weight_data",nw="model_metadata";function Am(r){return{info:[zo,r,Em].join(xr),topology:[zo,r,ew].join(xr),weightSpecs:[zo,r,rw].join(xr),weightData:[zo,r,ow].join(xr),modelMetadata:[zo,r,nw].join(xr)}}function $m(r){for(let t of Object.values(r))window.localStorage.removeItem(t)}function sw(r){let t=r.split(xr);if(t.length<3)throw new Error("Invalid key format: ".concat(r));return t.slice(1,t.length-1).join(xr)}function aw(r){return r.startsWith(Qe.URL_SCHEME)?r.slice(Qe.URL_SCHEME.length):r}var Qe=class{constructor(t){if(!rt().getBool("IS_BROWSER")||typeof window>"u"||typeof window.localStorage>"u")throw new Error("The current environment does not support local storage.");if(this.LS=window.localStorage,t==null||!t)throw new Error("For local storage, modelPath must not be null, undefined or empty.");this.modelPath=t,this.keys=Am(this.modelPath)}async save(t){if(t.modelTopology instanceof ArrayBuffer)throw new Error("BrowserLocalStorage.save() does not support saving model topology in binary formats yet.");{let e=JSON.stringify(t.modelTopology),o=JSON.stringify(t.weightSpecs),n=Ze(t),s=te.join(t.weightData);try{this.LS.setItem(this.keys.info,JSON.stringify(n)),this.LS.setItem(this.keys.topology,e),this.LS.setItem(this.keys.weightSpecs,o),this.LS.setItem(this.keys.weightData,xm(s));let a={format:t.format,generatedBy:t.generatedBy,convertedBy:t.convertedBy,signature:t.signature!=null?t.signature:void 0,userDefinedMetadata:t.userDefinedMetadata!=null?t.userDefinedMetadata:void 0,modelInitializer:t.modelInitializer!=null?t.modelInitializer:void 0,initializerSignature:t.initializerSignature!=null?t.initializerSignature:void 0,trainingConfig:t.trainingConfig!=null?t.trainingConfig:void 0};return this.LS.setItem(this.keys.modelMetadata,JSON.stringify(a)),{modelArtifactsInfo:n}}catch{throw $m(this.keys),new Error("Failed to save model '".concat(this.modelPath,"' to local storage: ")+"size quota being exceeded is a possible cause of this failure: "+"modelTopologyBytes=".concat(n.modelTopologyBytes,", ")+"weightSpecsBytes=".concat(n.weightSpecsBytes,", ")+"weightDataBytes=".concat(n.weightDataBytes,"."))}}}async load(){let t=JSON.parse(this.LS.getItem(this.keys.info));if(t==null)throw new Error("In local storage, there is no model with name '".concat(this.modelPath,"'"));if(t.modelTopologyType!=="JSON")throw new Error("BrowserLocalStorage does not support loading non-JSON model topology yet.");let e={},o=JSON.parse(this.LS.getItem(this.keys.topology));if(o==null)throw new Error("In local storage, the topology of model '".concat(this.modelPath,"' ")+"is missing.");e.modelTopology=o;let n=JSON.parse(this.LS.getItem(this.keys.weightSpecs));if(n==null)throw new Error("In local storage, the weight specs of model '".concat(this.modelPath,"' ")+"are missing.");e.weightSpecs=n;let s=this.LS.getItem(this.keys.modelMetadata);if(s!=null){let i=JSON.parse(s);e.format=i.format,e.generatedBy=i.generatedBy,e.convertedBy=i.convertedBy,i.signature!=null&&(e.signature=i.signature),i.userDefinedMetadata!=null&&(e.userDefinedMetadata=i.userDefinedMetadata),i.modelInitializer!=null&&(e.modelInitializer=i.modelInitializer),i.initializerSignature!=null&&(e.initializerSignature=i.initializerSignature),i.trainingConfig!=null&&(e.trainingConfig=i.trainingConfig)}let a=this.LS.getItem(this.keys.weightData);if(a==null)throw new Error("In local storage, the binary weight values of model "+"'".concat(this.modelPath,"' are missing."));return e.weightData=bm(a),e}};Qe.URL_SCHEME="localstorage://";var Cm=r=>rt().getBool("IS_BROWSER")&&!Array.isArray(r)&&r.startsWith(Qe.URL_SCHEME)?iw(r.slice(Qe.URL_SCHEME.length)):null;Kt.registerSaveRouter(Cm);Kt.registerLoadRouter(Cm);function iw(r){return new Qe(r)}var Ci=class{constructor(){S(rt().getBool("IS_BROWSER"),()=>"Current environment is not a web browser"),S(typeof window>"u"||typeof window.localStorage<"u",()=>"Current browser does not appear to support localStorage"),this.LS=window.localStorage}async listModels(){let t={},e=zo+xr,o=xr+Em;for(let n=0;n<this.LS.length;++n){let s=this.LS.key(n);if(s.startsWith(e)&&s.endsWith(o)){let a=sw(s);t[a]=JSON.parse(this.LS.getItem(s))}}return t}async removeModel(t){t=aw(t);let e=Am(t);if(this.LS.getItem(e.info)==null)throw new Error("Cannot find model at path '".concat(t,"'"));let o=JSON.parse(this.LS.getItem(e.info));return $m(e),o}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Lo="://",Ue=class r{constructor(){this.managers={}}static getInstance(){return r.instance==null&&(r.instance=new r),r.instance}static registerManager(t,e){S(t!=null,()=>"scheme must not be undefined or null."),t.endsWith(Lo)&&(t=t.slice(0,t.indexOf(Lo))),S(t.length>0,()=>"scheme must not be an empty string.");let o=r.getInstance();S(o.managers[t]==null,()=>"A model store manager is already registered for scheme '".concat(t,"'.")),o.managers[t]=e}static getManager(t){let e=r.getInstance().managers[t];if(e==null)throw new Error("Cannot find model manager for scheme '".concat(t,"'"));return e}static getSchemes(){return Object.keys(r.getInstance().managers)}};function Di(r){if(r.indexOf(Lo)===-1)throw new Error("The url string provided does not contain a scheme. Supported schemes are: "+"".concat(Ue.getSchemes().join(",")));return{scheme:r.split(Lo)[0],path:r.split(Lo)[1]}}async function Dm(r,t,e=!1){S(r!==t,()=>"Old path and new path are the same: '".concat(r,"'"));let o=Kt.getLoadHandlers(r);S(o.length>0,()=>"Copying failed because no load handler is found for source URL ".concat(r,".")),S(o.length<2,()=>"Copying failed because more than one (".concat(o.length,") ")+"load handlers for source URL ".concat(r,"."));let n=o[0],s=Kt.getSaveHandlers(t);S(s.length>0,()=>"Copying failed because no save handler is found for destination "+"URL ".concat(t,".")),S(s.length<2,()=>"Copying failed because more than one (".concat(o.length,") ")+"save handlers for destination URL ".concat(t,"."));let a=s[0],i=Di(r).scheme,p=Di(r).path,c=i===Di(r).scheme,l=await n.load();e&&c&&await Ue.getManager(i).removeModel(p);let u=await a.save(l);return e&&!c&&await Ue.getManager(i).removeModel(p),u.modelArtifactsInfo}async function Fm(){let r=Ue.getSchemes(),t={};for(let e of r){let o=await Ue.getManager(e).listModels();for(let n in o){let s=e+Lo+n;t[s]=o[n]}}return t}async function _m(r){let t=Di(r);return Ue.getManager(t.scheme).removeModel(t.path)}async function Om(r,t){return Dm(r,t,!1)}async function Rm(r,t){return Dm(r,t,!0)}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var qc=class{constructor(){this.messageName="setTimeoutCustom",this.functionRefs=[],this.handledMessageCount=0,this.hasEventListener=!1}fetch(t,e){return fetch(t,e)}now(){return performance.now()}encode(t,e){if(e!=="utf-8"&&e!=="utf8")throw new Error("Browser's encoder only supports utf-8, but got ".concat(e));return this.textEncoder==null&&(this.textEncoder=new TextEncoder),this.textEncoder.encode(t)}decode(t,e){return new TextDecoder(e).decode(t)}setTimeoutCustom(t,e){if(typeof window>"u"||!rt().getBool("USE_SETTIMEOUTCUSTOM")){setTimeout(t,e);return}this.functionRefs.push(t),setTimeout(()=>{window.postMessage({name:this.messageName,index:this.functionRefs.length-1},"*")},e),this.hasEventListener||(this.hasEventListener=!0,window.addEventListener("message",o=>{if(o.source===window&&o.data.name===this.messageName){o.stopPropagation();let n=this.functionRefs[o.data.index];n(),this.handledMessageCount++,this.handledMessageCount===this.functionRefs.length&&(this.functionRefs=[],this.handledMessageCount=0)}},!0))}isTypedArray(t){return yi(t)}};if(rt().get("IS_BROWSER")){rt().setPlatform("browser",new qc);try{Ue.registerManager(Qe.URL_SCHEME,new Ci)}catch{}try{Ue.registerManager(Je.URL_SCHEME,new $i)}catch{}}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var pw={importFetch:()=>Mm()},Hc;var Uc=class{constructor(){this.util=Pm(),this.textEncoder=new this.util.TextEncoder}fetch(t,e){return rt().global.fetch!=null?rt().global.fetch(t,e):(Hc==null&&(Hc=pw.importFetch()),Hc(t,e))}now(){let t=process.hrtime();return t[0]*1e3+t[1]/1e6}encode(t,e){if(e!=="utf-8"&&e!=="utf8")throw new Error("Node built-in encoder only supports utf-8, but got ".concat(e));return this.textEncoder.encode(t)}decode(t,e){return t.length===0?"":new this.util.TextDecoder(e).decode(t)}isTypedArray(t){return this.util.types.isFloat32Array(t)||this.util.types.isInt32Array(t)||this.util.types.isUint8Array(t)||this.util.types.isUint8ClampedArray(t)}};rt().get("IS_NODE")&&!rt().get("IS_BROWSER")&&rt().setPlatform("node",new Uc);/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function et(r,t="float32",e){return t=t||"float32",Dt(r),new Nt(r,t,e)}/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function cw(r,t){let e=y(r,"x","cast");if(!mc(t))throw new Error("Failed to cast to unknown dtype ".concat(t));if(t==="string"&&e.dtype!=="string"||t!=="string"&&e.dtype==="string")throw new Error("Only strings can be casted to strings");let o={x:e},n={dtype:t};return T.runKernel($o,o,n)}var Tt=N({cast_:cw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lw(r){let e={x:y(r,"x","clone","string_or_numeric")};return T.runKernel(Co,e)}var Ie=N({clone_:lw});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Fi(r,t=!1){console.log(r.toString(t))}/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */Rc();var uw={buffer:et,cast:Tt,clone:Ie,print:Fi};om(uw);/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mw(r,t){let e=y(r,"a","add"),o=y(t,"b","add");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel("Add",n)}var Q=N({add_:mw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fw(r,t){let e=y(r,"a","floorDiv"),o=y(t,"b","floorDiv");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel(kn,n)}var _i=N({floorDiv_:fw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dw(r,t){let e=y(r,"a","div"),o=y(t,"b","div");if([e,o]=lt(e,o),e.dtype==="int32"&&o.dtype==="int32")return _i(e,o);let n={a:e,b:o},s={};return T.runKernel(wn,n,s)}var gt=N({div_:dw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hw(r,t){let e=y(r,"a","mul"),o=y(t,"b","mul");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel(Vn,n)}var H=N({mul_:hw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function gw(r){let t=y(r,"x","abs");if(t.dtype==="complex64"){let e={x:t};return T.runKernel(js,e)}else{let e={x:t};return T.runKernel("Abs",e)}}var Yt=N({abs_:gw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yw(r){let e={x:y(r,"x","acos")};return T.runKernel(ln,e)}var Bm=N({acos_:yw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xw(r){let e={x:y(r,"x","acosh")};return T.runKernel(un,e)}var Vm=N({acosh_:xw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function bw(r){S(Array.isArray(r),()=>"The argument passed to tf.addN() must be a list of tensors"),S(r.length>=1,()=>"Must pass at least one tensor to tf.addN(), but got "+"".concat(r.length));let t=r.map((n,s)=>y(n,"tensors".concat(s),"addN")),e=t[0];t.forEach(n=>{if(n.dtype!==e.dtype)throw new Error("All tensors passed to tf.addN() must have the same dtype")}),t.forEach(n=>{if(!we(n.shape,e.shape))throw new Error("All tensors passed to tf.addN() must have the same shape")});let o=t;return T.runKernel(Bs,o)}var zm=N({addN_:bw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Nw(r,t=null,e=!1){let n={x:y(r,"x","all","bool")},s={axis:t,keepDims:e};return T.runKernel("All",n,s)}var Gm=N({all_:Nw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ww(r,t=null,e=!1){let n={x:y(r,"x","any","bool")},s={axis:t,keepDims:e};return T.runKernel("Any",n,s)}var qm=N({any_:ww});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Tw(r,t=0){let o={x:y(r,"x","argMax")},n={axis:t};return T.runKernel(Vs,o,n)}var Hm=N({argMax_:Tw});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Sw(r,t=0){let o={x:y(r,"x","argMin")},n={axis:t};return T.runKernel(zs,o,n)}var Um=N({argMin_:Sw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Iw(r){let e={x:y(r,"x","asin")};return T.runKernel(mn,e)}var Km=N({asin_:Iw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function kw(r){let e={x:y(r,"x","asinh")};return T.runKernel(fn,e)}var jm=N({asinh_:kw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function vw(r){let e={x:y(r,"x","atan")};return T.runKernel(dn,e)}var Xm=N({atan_:vw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ew(r,t){let e=y(r,"a","atan2"),o=y(t,"b","atan2");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel(gn,n)}var Ym=N({atan2_:Ew});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Aw(r){let e={x:y(r,"x","atanh")};return T.runKernel(hn,e)}var Zm=N({atanh_:Aw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $w(r,t,e,o,n="NHWC",s){let a=r[3],i=[...t,a],p=Qm(n);return io(r,i,e,s,o,null,null,p)}function Xc(r,t,e,o,n,s,a="channelsLast"){let[i,p]=ms(t),c;if(a==="channelsLast")c=[i,p,r[3],r[3]];else if(a==="channelsFirst")c=[i,p,r[1],r[1]];else throw new Error("Unknown dataFormat ".concat(a));return io(r,c,e,o,n,s,!1,a)}function Cw(r,t,e,o,n,s,a="NDHWC"){let[i,p,c]=jc(t),l,u;if(a==="NDHWC")u="channelsLast",l=[i,p,c,r[4],r[4]];else if(a==="NCDHW")u="channelsFirst",l=[i,p,c,r[1],r[1]];else throw new Error("Unknown dataFormat ".concat(a));return Jm(r,l,e,o,n,!1,u,s)}function io(r,t,e,o,n,s,a=!1,i="channelsLast"){let[p,c,l,u]=[-1,-1,-1,-1];if(i==="channelsLast")[p,c,l,u]=r;else if(i==="channelsFirst")[p,u,c,l]=r;else throw new Error("Unknown dataFormat ".concat(i));let[m,f,,h]=t,[x,d]=ms(e),[b,k]=ms(o),I=Go(m,b),v=Go(f,k),{padInfo:E,outHeight:A,outWidth:$}=_w(n,c,l,x,d,I,v,s,i),D=a?h*u:h,_;return i==="channelsFirst"?_=[p,D,A,$]:i==="channelsLast"&&(_=[p,A,$,D]),{batchSize:p,dataFormat:i,inHeight:c,inWidth:l,inChannels:u,outHeight:A,outWidth:$,outChannels:D,padInfo:E,strideHeight:x,strideWidth:d,filterHeight:m,filterWidth:f,effectiveFilterHeight:I,effectiveFilterWidth:v,dilationHeight:b,dilationWidth:k,inShape:r,outShape:_,filterShape:t}}function Jm(r,t,e,o,n,s=!1,a="channelsLast",i){let[p,c,l,u,m]=[-1,-1,-1,-1,-1];if(a==="channelsLast")[p,c,l,u,m]=r;else if(a==="channelsFirst")[p,m,c,l,u]=r;else throw new Error("Unknown dataFormat ".concat(a));let[f,h,x,,d]=t,[b,k,I]=jc(e),[v,E,A]=jc(o),$=Go(f,v),D=Go(h,E),_=Go(x,A),{padInfo:O,outDepth:R,outHeight:z,outWidth:M}=Ow(n,c,l,u,b,k,I,$,D,_,i),V=s?d*m:d,B;return a==="channelsFirst"?B=[p,V,R,z,M]:a==="channelsLast"&&(B=[p,R,z,M,V]),{batchSize:p,dataFormat:a,inDepth:c,inHeight:l,inWidth:u,inChannels:m,outDepth:R,outHeight:z,outWidth:M,outChannels:V,padInfo:O,strideDepth:b,strideHeight:k,strideWidth:I,filterDepth:f,filterHeight:h,filterWidth:x,effectiveFilterDepth:$,effectiveFilterHeight:D,effectiveFilterWidth:_,dilationDepth:v,dilationHeight:E,dilationWidth:A,inShape:r,outShape:B,filterShape:t}}function Dw(r,t,e,o,n){o==null&&(o=Yc(r,t,e));let s=r[0],a=r[1],i=fs((s-t+2*o)/e+1,n),p=fs((a-t+2*o)/e+1,n);return[i,p]}function Fw(r,t,e,o,n,s){n==null&&(n=Yc(r,t[0],o[0]));let a=[0,0,0,e];for(let i=0;i<3;i++)r[i]+2*n>=t[i]&&(a[i]=fs((r[i]-t[i]+2*n)/o[i]+1,s));return a}function Yc(r,t,e,o=1){let n=Go(t,o);return Math.floor((r[0]*(e-1)-e+n)/2)}function ms(r){return typeof r=="number"?[r,r,r]:r.length===2?[r[0],r[1],1]:r}function jc(r){return typeof r=="number"?[r,r,r]:r}function Go(r,t){return t<=1?r:r+(r-1)*(t-1)}function _w(r,t,e,o,n,s,a,i,p){let c,l,u;if(typeof r=="number"){c={top:r,bottom:r,left:r,right:r,type:r===0?"VALID":"NUMBER"};let f=Dw([t,e],s,o,r,i);l=f[0],u=f[1]}else if(r==="same"){l=Math.ceil(t/o),u=Math.ceil(e/n);let m=Math.max(0,(l-1)*o+s-t),f=Math.max(0,(u-1)*n+a-e),h=Math.floor(m/2),x=m-h,d=Math.floor(f/2),b=f-d;c={top:h,bottom:x,left:d,right:b,type:"SAME"}}else if(r==="valid")c={top:0,bottom:0,left:0,right:0,type:"VALID"},l=Math.ceil((t-s+1)/o),u=Math.ceil((e-a+1)/n);else if(typeof r=="object"){let m=p==="channelsLast"?r[1][0]:r[2][0],f=p==="channelsLast"?r[1][1]:r[2][1],h=p==="channelsLast"?r[2][0]:r[3][0],x=p==="channelsLast"?r[2][1]:r[3][1];c={top:m,bottom:f,left:h,right:x,type:m===0&&f===0&&h===0&&x===0?"VALID":"EXPLICIT"},l=fs((t-s+m+f)/o+1,i),u=fs((e-a+h+x)/n+1,i)}else throw Error("Unknown padding parameter: ".concat(r));return{padInfo:c,outHeight:l,outWidth:u}}function Ow(r,t,e,o,n,s,a,i,p,c,l){let u,m,f,h;if(r==="valid"&&(r=0),typeof r=="number"){u={top:r,bottom:r,left:r,right:r,front:r,back:r,type:r===0?"VALID":"NUMBER"};let d=Fw([t,e,o,1],[i,p,c],1,[n,s,a],r,l);m=d[0],f=d[1],h=d[2]}else if(r==="same"){m=Math.ceil(t/n),f=Math.ceil(e/s),h=Math.ceil(o/a);let x=(m-1)*n+i-t,d=(f-1)*s+p-e,b=(h-1)*a+c-o,k=Math.floor(x/2),I=x-k,v=Math.floor(d/2),E=d-v,A=Math.floor(b/2),$=b-A;u={top:v,bottom:E,left:A,right:$,front:k,back:I,type:"SAME"}}else throw Error("Unknown padding parameter: ".concat(r));return{padInfo:u,outDepth:m,outHeight:f,outWidth:h}}function fs(r,t){if(!t)return Math.trunc(r);switch(t){case"round":return Math.round(r);case"ceil":return Math.ceil(r);case"floor":return Math.floor(r);default:throw new Error("Unknown roundingMode ".concat(t))}}function ao(r){let[t,e,o]=ms(r);return t===1&&e===1&&o===1}function se(r,t){return ao(r)||ao(t)}function tr(r){return ms(r).every(t=>t>0)}function Qm(r){if(r==="NHWC")return"channelsLast";if(r==="NCHW")return"channelsFirst";throw new Error("Unknown dataFormat ".concat(r))}function Wt(r,t,e){if(e!=null){if(typeof t=="string")throw Error("Error in ".concat(r,": pad must be an integer when using ")+"dimRoundingMode ".concat(e," but got pad ").concat(t,"."));if(typeof t=="number")S(dr(t),()=>"Error in ".concat(r,": pad must be an integer when using ")+"dimRoundingMode ".concat(e," but got pad ").concat(t,"."));else if(typeof t=="object")t.forEach(o=>{o.forEach(n=>{S(dr(n),()=>"Error in ".concat(r,": pad must be an integer when using ")+"dimRoundingMode ".concat(e," but got pad ").concat(n,"."))})});else throw Error("Error in ".concat(r,": Unknown padding parameter: ").concat(t))}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Rw(r,t){let o={x:y(r,"x","reshape","string_or_numeric")},n={shape:t};return T.runKernel(Ga,o,n)}var F=N({reshape_:Rw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Mw(r,t,e,o,n){let s=y(r,"x","avgPool","float32"),a=1;S(se(e,a),()=>"Error in avgPool: Either strides or dilations must be 1. "+"Got strides ".concat(e," and dilations '").concat(a,"'"));let i=s,p=!1;s.rank===3&&(p=!0,i=F(s,[1,s.shape[0],s.shape[1],s.shape[2]])),S(i.rank===4,()=>"Error in avgPool: x must be rank 4 but got rank ".concat(i.rank,".")),Wt("avgPool",o,n);let c={x:i},l={filterSize:t,strides:e,pad:o,dimRoundingMode:n},u=T.runKernel(Ls,c,l);return u=Tt(u,s.dtype),p?F(u,[u.shape[1],u.shape[2],u.shape[3]]):u}var Oi=N({avgPool_:Mw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Pw(r,t,e,o,n,s="NDHWC"){let a=y(r,"x","avgPool3d","float32"),i=a,p=!1;a.rank===4&&(p=!0,i=F(a,[1,a.shape[0],a.shape[1],a.shape[2],a.shape[3]])),S(i.rank===5,()=>"Error in avgPool3d: x must be rank 5 but got rank ".concat(i.rank,".")),S(s==="NDHWC",()=>"Error in avgPool3d: Only NDHWC is currently supported, "+"but got dataFormat of ".concat(s)),S(typeof e=="number"&&e>0||Array.isArray(e)&&e[0]>0&&e[1]>0&&e[2]>0,()=>"Error in avgPool3d: Stride must be > 0, but got '".concat(e,"'")),Wt("avgPool3d",o,n);let c={x:i},l={filterSize:t,strides:e,pad:o,dimRoundingMode:n,dataFormat:s},u=T.runKernel(Gs,c,l);return u=Tt(u,i.dtype),p?F(u,[u.shape[1],u.shape[2],u.shape[3],u.shape[4]]):u}var tf=N({avgPool3d_:Pw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Bw(r,t=0){S(r.length>=1,()=>"Pass at least one tensor to concat");let e=no(r,"tensors","concat","string_or_numeric");if(e[0].dtype==="complex64"&&e.forEach(s=>{if(s.dtype!=="complex64")throw new Error("Cannot concatenate complex64 tensors with a tensor\n          with dtype ".concat(s.dtype,". "))}),e.length===1)return Ie(e[0]);let o=e,n={axis:t};return T.runKernel(Xs,o,n)}var At=N({concat_:Bw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Vw(r,t,e=!1,o=!1){let n=y(r,"a","matMul"),s=y(t,"b","matMul");[n,s]=lt(n,s);let a={a:n,b:s},i={transposeA:e,transposeB:o};return T.runKernel(Ws,a,i)}var St=N({matMul_:Vw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zw(r){let e={x:y(r,"x","sigmoid","float32")};return T.runKernel(Xn,e)}var rr=N({sigmoid_:zw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Lw(r,t,e){let o=y(r,"x","slice","string_or_numeric");if(o.rank===0)throw new Error("Slicing scalar is not possible");let n={x:o},s={begin:t,size:e};return T.runKernel(Ya,n,s)}var yt=N({slice_:Lw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Gw(r){let e={x:y(r,"x","tanh","float32")};return T.runKernel(ts,e)}var ds=N({tanh_:Gw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ww(r,t,e,o,n,s){let a=y(r,"forgetBias","basicLSTMCell"),i=y(t,"lstmKernel","basicLSTMCell"),p=y(e,"lstmBias","basicLSTMCell"),c=y(o,"data","basicLSTMCell"),l=y(n,"c","basicLSTMCell"),u=y(s,"h","basicLSTMCell"),m=At([c,u],1),f=St(m,i),h=Q(f,p),x=h.shape[0],d=h.shape[1]/4,b=[x,d],k=yt(h,[0,0],b),I=yt(h,[0,d],b),v=yt(h,[0,d*2],b),E=yt(h,[0,d*3],b),A=Q(H(rr(k),ds(I)),H(l,rr(Q(a,v)))),$=H(ds(A),rr(E));return[A,$]}var ef=N({basicLSTMCell_:Ww});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function qw(r,t,e){let o=y(r,"x","batchToSpaceND"),n=t.reduce((i,p)=>i*p);S(o.rank>=1+t.length,()=>"input rank is ".concat(o.rank," but should be > than blockShape.length ").concat(t.length)),S(e.length===t.length,()=>"crops.length is ".concat(e.length," but should be equal to blockShape.length  ").concat(t.length)),S(o.shape[0]%n===0,()=>"input tensor batch is ".concat(o.shape[0]," but is not divisible by the product of ")+"the elements of blockShape ".concat(t.join(" * ")," === ").concat(n));let s={x:o},a={blockShape:t,crops:e};return T.runKernel(qs,s,a)}var Ri=N({batchToSpaceND_:qw});function rf(r){let t;return r.rank===0||r.rank===1?t=F(r,[1,1,1,r.size]):r.rank===2?t=F(r,[1,1,r.shape[0],r.shape[1]]):r.rank===3?t=F(r,[1,r.shape[0],r.shape[1],r.shape[2]]):t=r,t}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Hw(r,t,e,o,n,s){s==null&&(s=.001);let a=y(r,"x","batchNorm"),i=y(t,"mean","batchNorm"),p=y(e,"variance","batchNorm"),c;n!=null&&(c=y(n,"scale","batchNorm"));let l;o!=null&&(l=y(o,"offset","batchNorm")),S(i.rank===p.rank,()=>"Batch normalization gradient requires mean and variance to have equal ranks."),S(l==null||i.rank===l.rank,()=>"Batch normalization gradient requires mean and offset to have equal ranks."),S(c==null||i.rank===c.rank,()=>"Batch normalization gradient requires mean and scale to have equal ranks.");let m={x:rf(a),scale:c,offset:l,mean:i,variance:p},f={varianceEpsilon:s},h=T.runKernel(ha,m,f);return F(h,a.shape)}var Mr=N({batchNorm_:Hw});function Uw(r,t,e,o,n,s){let a=y(r,"x","batchNorm"),i=y(t,"mean","batchNorm"),p=y(e,"variance","batchNorm"),c;n!=null&&(c=y(n,"scale","batchNorm"));let l;return o!=null&&(l=y(o,"offset","batchNorm")),S(a.rank===2,()=>"Error in batchNorm2D: x must be rank 2 but got rank "+"".concat(a.rank,".")),S(i.rank===2||i.rank===1,()=>"Error in batchNorm2D: mean must be rank 2 or rank 1 but "+"got rank ".concat(i.rank,".")),S(p.rank===2||p.rank===1,()=>"Error in batchNorm2D: variance must be rank 2 or rank 1 "+"but got rank ".concat(p.rank,".")),c!=null&&S(c.rank===2||c.rank===1,()=>"Error in batchNorm2D: scale must be rank 2 or rank 1 "+"but got rank ".concat(c.rank,".")),l!=null&&S(l.rank===2||l.rank===1,()=>"Error in batchNorm2D: offset must be rank 2 or rank 1 "+"but got rank ".concat(l.rank,".")),Mr(a,i,p,l,c,s)}var of=N({batchNorm2d_:Uw});function Kw(r,t,e,o,n,s){let a=y(r,"x","batchNorm"),i=y(t,"mean","batchNorm"),p=y(e,"variance","batchNorm"),c;n!=null&&(c=y(n,"scale","batchNorm"));let l;return o!=null&&(l=y(o,"offset","batchNorm")),S(a.rank===3,()=>"Error in batchNorm3D: x must be rank 3 but got rank "+"".concat(a.rank,".")),S(i.rank===3||i.rank===1,()=>"Error in batchNorm3D: mean must be rank 3 or rank 1 but "+"got rank ".concat(i.rank,".")),S(p.rank===3||p.rank===1,()=>"Error in batchNorm3D: variance must be rank 3 or rank 1 "+"but got rank ".concat(p.rank,".")),c!=null&&S(c.rank===3||c.rank===1,()=>"Error in batchNorm3D: scale must be rank 3 or rank 1 "+"but got rank ".concat(c.rank,".")),l!=null&&S(l.rank===3||l.rank===1,()=>"Error in batchNorm3D: offset must be rank 3 or rank 1 "+"but got rank ".concat(l.rank,".")),Mr(a,i,p,l,c,s)}var nf=N({batchNorm3d_:Kw});function jw(r,t,e,o,n,s){let a=y(r,"x","batchNorm"),i=y(t,"mean","batchNorm"),p=y(e,"variance","batchNorm"),c;n!=null&&(c=y(n,"scale","batchNorm"));let l;return o!=null&&(l=y(o,"offset","batchNorm")),S(a.rank===4,()=>"Error in batchNorm4D: x must be rank 4 but got rank "+"".concat(a.rank,".")),S(i.rank===4||i.rank===1,()=>"Error in batchNorm4D: mean must be rank 4 or rank 1 but "+"got rank ".concat(i.rank,".")),S(p.rank===4||p.rank===1,()=>"Error in batchNorm4D: variance must be rank 4 or rank 1 "+"but got rank ".concat(p.rank,".")),c!=null&&S(c.rank===4||c.rank===1,()=>"Error in batchNorm4D: scale must be rank 4 or rank 1 "+"but got rank ".concat(c.rank,".")),l!=null&&S(l.rank===4||l.rank===1,()=>"Error in batchNorm4D: offset must be rank 4 or rank 1 "+"but got rank ".concat(l.rank,".")),Mr(a,i,p,l,c,s)}var sf=N({batchNorm4d_:jw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Xw(r,t,e){let o=y(r,"x","bincount"),n=y(t,"weights","bincount");S(o.dtype==="int32",()=>"Error in bincount: input "+"dtype must be int32, but got ".concat(o.dtype)),S(e>=0,()=>"size must be non-negative, but got ".concat(e,".")),S(n.size===o.size||n.size===0,()=>"Error in bincount: weights must have the same size as input or"+"0-length, but got input shape: ".concat(o.shape,", weights shape: ")+"".concat(n.shape,"."));let s={x:o,weights:n},a={size:e};return T.runKernel(Hs,s,a)}var Mi=N({bincount_:Xw});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Yw(r,t){let e=y(r,"x","bitwiseAnd"),o=y(t,"y","bitwiseAnd");if(!we(e.shape,o.shape))throw new Error("BitwiseAnd: Tensors must have the same shape. x: ".concat(e.shape,", y: ").concat(o.shape));if(e.dtype!=="int32"||o.dtype!=="int32")throw new Error("BitwiseAnd: Only supports 'int32' values in tensor, found type of x: ".concat(e.dtype," and type of y: ").concat(o.dtype));let n={a:e,b:o};return T.runKernel(yn,n)}var af=N({bitwiseAnd_:Yw});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Zw(r,t){let e=y(r,"s0","broadcastArgs","int32"),o=y(t,"s1","broadcastArgs","int32");if(e.rank!==1)throw new Error("broadcastArgs(): first input must be a vector (rank=1). "+"Has rank ".concat(e.rank));if(o.rank!==1)throw new Error("broadcastArgs(): second input must be a vector (rank=1). "+"Has rank ".concat(o.rank));let n={s0:e,s1:o};return T.runKernel(Us,n)}var pf=N({broadcastArgs_:Zw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Jw(r,t){let e=y(r,"broadcastTo","x"),o=e.shape;if(Dt(t),t.length<e.rank)throw new Error("broadcastTo(): shape.length=".concat(t.length," < input.rank=").concat(e.rank,"."));if(t.length>e.rank){let c=e.shape.slice();for(;c.length<t.length;)c.unshift(1);e=F(e,c)}let n=e.shape,s=Array.from(t);for(let c=t.length-1;c>=0;c--)if(n[c]===t[c])s[c]=1;else if(e.shape[c]!==1)throw new Error("broadcastTo(): [".concat(o,"] cannot be broadcast to [").concat(t,"]."));if(s.map((c,l)=>c>1?l:-1).filter(c=>c>=0).length===0)return Ie(e);let i={x:e},p={reps:s};return T.runKernel(Do,i,p)}var Pr=N({broadcastTo_:Jw});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Qw(r){let e={x:y(r,"x","ceil","float32")};return T.runKernel(xn,e)}var cf=N({ceil_:Qw});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function or(r,t,e){Dt(r),e=e||Dr(t);let o={shape:r,value:t,dtype:e};return T.runKernel(fa,{},o)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function tT(r,t,e){let o=y(r,"x","clipByValue");if(S(t<=e,()=>"Error in clip: min (".concat(t,") must be ")+"less than or equal to max (".concat(e,").")),t===e)return or(o.shape,t,o.dtype);let n={x:o},s={clipValueMin:t,clipValueMax:e};return T.runKernel(bn,n,s)}var lf=N({clipByValue_:tT});function eT(r){return At(r,0)}var uf=N({concat1d_:eT});function rT(r,t){return At(r,t)}var mf=N({concat2d_:rT});function oT(r,t){return At(r,t)}var ff=N({concat3d_:oT});function nT(r,t){return At(r,t)}var df=N({concat4d_:nT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sT(r,t,e,o,n="NHWC",s=[1,1],a){let i=y(r,"x","conv2d","float32"),p=y(t,"filter","conv2d","float32"),c=i,l=!1;i.rank===3&&(l=!0,c=F(i,[1,i.shape[0],i.shape[1],i.shape[2]])),S(c.rank===4,()=>"Error in conv2d: input must be rank 4, but got rank ".concat(c.rank,".")),S(p.rank===4,()=>"Error in conv2d: filter must be rank 4, but got rank "+"".concat(p.rank,".")),Wt("conv2d",o,a);let u=n==="NHWC"?c.shape[3]:c.shape[1];S(u===p.shape[2],()=>"Error in conv2d: depth of input (".concat(u,") must match ")+"input depth for filter ".concat(p.shape[2],".")),S(se(e,s),()=>"Error in conv2D: Either strides or dilations must be 1. "+"Got strides ".concat(e," and dilations '").concat(s,"'")),S(tr(s),()=>"Error in conv2D: Dilated rates should be larger than 0."),S(tr(e),()=>"Error in conv2D: Strides should be larger than 0.");let m={x:c,filter:p},f={strides:e,pad:o,dataFormat:n,dilations:s,dimRoundingMode:a},h=T.runKernel(Ys,m,f);return l?F(h,[h.shape[1],h.shape[2],h.shape[3]]):h}var Br=N({conv2d_:sT});function aT(r,t,e,o,n="NWC",s=1,a){let i=y(r,"x","conv1d"),p=y(t,"filter","conv1d"),c=i,l=!1;i.rank===2&&(l=!0,c=F(i,[1,i.shape[0],i.shape[1]])),S(c.rank===3,()=>"Error in conv1d: input must be rank 3, but got rank ".concat(c.rank,".")),S(p.rank===3,()=>"Error in conv1d: filter must be rank 3, but got rank "+"".concat(p.rank,".")),Wt("conv1d",o,a),S(c.shape[2]===p.shape[1],()=>"Error in conv1d: depth of input (".concat(c.shape[2],") must match ")+"input depth for filter ".concat(p.shape[1],".")),S(se(e,s),()=>"Error in conv1D: Either stride or dilation must be 1. "+"Got stride ".concat(e," and dilation '").concat(s,"'")),S(tr(s),()=>"Error in conv1D: Dilated rates should be larger than 0."),S(tr(e),()=>"Error in conv1D: Stride should be larger than 0."),S(n==="NWC",()=>"Error in conv1d: got dataFormat of ".concat(n," but only NWC is currently supported."));let u=F(p,[1,p.shape[0],p.shape[1],p.shape[2]]),m=F(c,[c.shape[0],1,c.shape[1],c.shape[2]]),d=Br(m,u,[1,e],o,"NHWC",[1,s],a);return l?F(d,[d.shape[2],d.shape[3]]):F(d,[d.shape[0],d.shape[2],d.shape[3]])}var hf=N({conv1d_:aT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function iT(r,t,e,o,n,s="NHWC",a){S(r.length===t.rank,()=>"Length of inShape "+"(".concat(r.length,") and rank of dy (").concat(t.rank,") must match"));let i=r,p=t,c=!1;t.rank===3&&(c=!0,p=F(t,[1,t.shape[0],t.shape[1],t.shape[2]]),i=[1,r[0],r[1],r[2]]),S(i.length===4,()=>"Error in conv2dDerInput: inShape must be length 4, but got length "+"".concat(i.length,".")),S(p.rank===4,()=>"Error in conv2dDerInput: dy must be rank 4, but got "+"rank ".concat(p.rank)),S(e.rank===4,()=>"Error in conv2dDerInput: filter must be rank 4, but got "+"rank ".concat(e.rank));let l=s==="NHWC"?i[3]:i[1],u=s==="NHWC"?p.shape[3]:p.shape[1];S(l===e.shape[2],()=>"Error in conv2dDerInput: depth of input (".concat(l,") must ")+"match input depth for filter ".concat(e.shape[2],".")),S(u===e.shape[3],()=>"Error in conv2dDerInput: depth of output (".concat(u,") must ")+"match output depth for filter ".concat(e.shape[3],".")),Wt("conv2dDerInput",n,a);let m={dy:p,filter:e},f={strides:o,pad:n,dataFormat:s,dimRoundingMode:a,inputShape:i},h=T.runKernel(Js,m,f);return c?F(h,[h.shape[1],h.shape[2],h.shape[3]]):h}var Pi=N({conv2DBackpropInput_:iT});function pT(r,t,e,o,n,s){let a=y(r,"x","conv2dTranspose"),i=y(t,"filter","conv2dTranspose");return Pi(e,a,i,o,n,"NHWC",s)}var gf=N({conv2dTranspose_:pT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function cT(r,t,e,o,n="NDHWC",s=[1,1,1]){let a=y(r,"x","conv3d"),i=y(t,"filter","conv3d"),p=a,c=!1;a.rank===4&&(c=!0,p=F(a,[1,a.shape[0],a.shape[1],a.shape[2],a.shape[3]])),S(p.rank===5,()=>"Error in conv3d: input must be rank 5, but got rank ".concat(p.rank,".")),S(i.rank===5,()=>"Error in conv3d: filter must be rank 5, but got rank "+"".concat(i.rank,".")),S(p.shape[4]===i.shape[3],()=>"Error in conv3d: depth of input (".concat(p.shape[4],") must match ")+"input depth for filter ".concat(i.shape[3],".")),S(se(e,s),()=>"Error in conv3D: Either strides or dilations must be 1. "+"Got strides ".concat(e," and dilations '").concat(s,"'")),S(n==="NDHWC",()=>"Error in conv3d: got dataFormat of ".concat(n," but only NDHWC is currently supported.")),S(tr(s),()=>"Error in conv3D: Dilated rates should be larger than 0."),S(tr(e),()=>"Error in conv3D: Strides should be larger than 0.");let l={x:p,filter:i},u={strides:e,pad:o,dataFormat:n,dilations:s},m=T.runKernel(Qs,l,u);return c?F(m,[m.shape[1],m.shape[2],m.shape[3],m.shape[4]]):m}var yf=N({conv3d_:cT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lT(r,t,e,o,n){S(r.length===t.rank,()=>"Length of inShape "+"(".concat(r.length,") and rank of dy (").concat(t.rank,") must match"));let s=r,a=t,i=!1;t.rank===4&&(i=!0,a=F(t,[1,t.shape[0],t.shape[1],t.shape[2],t.shape[3]]),s=[1,r[0],r[1],r[2],r[3]]);let p=s[4],c=a.shape[4];S(s.length===5,()=>"Error in conv3dDerInput: inShape must be length 5, but got length "+"".concat(s.length,".")),S(a.rank===5,()=>"Error in conv3dDerInput: dy must be rank 5, but got "+"rank ".concat(a.rank)),S(e.rank===5,()=>"Error in conv3dDerInput: filter must be rank 5, but got "+"rank ".concat(e.rank)),S(p===e.shape[3],()=>"Error in conv3dDerInput: depth of input (".concat(p,") must ")+"match input depth for filter ".concat(e.shape[3],".")),S(c===e.shape[4],()=>"Error in conv3dDerInput: depth of output (".concat(c,") must ")+"match output depth for filter ".concat(e.shape[4],"."));let l={dy:a,filter:e},u={pad:n,strides:o,inputShape:s},m=T.runKernel(ta,l,u);return i?F(m,[m.shape[1],m.shape[2],m.shape[3],m.shape[4]]):m}var xf=N({conv3DBackpropInput_:lT});function uT(r,t,e,o,n){let s=y(r,"x","conv3dTranspose"),a=y(t,"filter","conv3dTranspose");return xf(e,s,a,o,n)}var bf=N({conv3dTranspose_:uT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mT(r){let e={x:y(r,"x","cos","float32")};return T.runKernel("Cos",e)}var Nf=N({cos_:mT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fT(r){let e={x:y(r,"x","cosh","float32")};return T.runKernel(Nn,e)}var wf=N({cosh_:fT});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the 'License');
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an 'AS IS' BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dT(r,t=0,e=!1,o=!1){let s={x:y(r,"x","cumprod")},a={axis:t,exclusive:e,reverse:o};return T.runKernel(ea,s,a)}var Tf=N({cumprod_:dT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hT(r,t=0,e=!1,o=!1){let s={x:y(r,"x","cumsum")},a={axis:t,exclusive:e,reverse:o};return T.runKernel(ra,s,a)}var Sf=N({cumsum_:hT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function gT(r,t,e,o=!1){let n=y(r,"x","denseBincount"),s=y(t,"weights","denseBincount");S(n.dtype==="int32",()=>"Error in denseBincount: input "+"dtype must be int32, but got ".concat(n.dtype)),S(n.rank<=2,()=>"Error in denseBincount: input must be at most rank 2, but got "+"rank ".concat(n.rank,".")),S(e>=0,()=>"size must be non-negative, but got ".concat(e,".")),S(s.size===n.size||s.size===0,()=>"Error in denseBincount: weights must have the same shape as x or "+"0-length, but got x shape: ".concat(n.shape,", weights shape: ")+"".concat(s.shape,"."));let a={x:n,weights:s},i={size:e,binaryOutput:o};return T.runKernel(na,a,i)}var If=N({denseBincount_:gT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yT(r,t,e="NHWC"){let o=y(r,"x","depthToSpace","float32"),n=e==="NHWC"?o.shape[1]:o.shape[2],s=e==="NHWC"?o.shape[2]:o.shape[3],a=e==="NHWC"?o.shape[3]:o.shape[1];S(t>1,()=>"blockSize should be > 1 for depthToSpace, but was: ".concat(t)),S(n*t>=0,()=>"Negative dimension size caused by overflow when multiplying\n    ".concat(n," and ").concat(t,"  for depthToSpace with input shape\n    ").concat(o.shape)),S(s*t>=0,()=>"Negative dimension size caused by overflow when multiplying\n    ".concat(s," and ").concat(t," for depthToSpace with input shape\n        ").concat(o.shape)),S(a%(t*t)===0,()=>"Dimension size must be evenly divisible by ".concat(t*t," but is ").concat(a," for depthToSpace with input shape ").concat(o.shape));let i={x:o},p={blockSize:t,dataFormat:e};return T.runKernel(sa,i,p)}var kf=N({depthToSpace_:yT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xT(r,t,e,o,n="NHWC",s=[1,1],a){let i=y(r,"x","depthwiseConv2d","float32"),p=y(t,"filter","depthwiseConv2d","float32"),c=i,l=!1;i.rank===3&&(l=!0,c=F(i,[1,i.shape[0],i.shape[1],i.shape[2]])),S(c.rank===4,()=>"Error in depthwiseConv2d: input must be rank 4, but got "+"rank ".concat(c.rank,".")),S(p.rank===4,()=>"Error in depthwiseConv2d: filter must be rank 4, but got rank "+"".concat(p.rank,"."));let u=n==="NHWC"?c.shape[3]:c.shape[1];S(u===p.shape[2],()=>"Error in depthwiseConv2d: number of input channels "+"(".concat(u,") must match the inChannels dimension in ")+"filter ".concat(p.shape[2],".")),Wt("depthwiseConv2d",o,a);let m={x:c,filter:p},f={strides:e,pad:o,dataFormat:n,dilations:s,dimRoundingMode:a},h=T.runKernel(aa,m,f);return l?F(h,[h.shape[1],h.shape[2],h.shape[3]]):h}var Wo=N({depthwiseConv2d_:xT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function bT(r){let e={x:y(r,"x","diag")};return T.runKernel(ca,e)}var vf=N({diag_:bT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function NT(r,t,e,o,n=[1,1],s="NHWC"){let a=y(r,"x","dilation2d"),i=y(t,"filter","dilation2d");S(a.rank===3||a.rank===4,()=>"Error in dilation2d: input must be rank 3 or 4, but got rank "+"".concat(a.rank,".")),S(i.rank===3,()=>"Error in dilation2d: filter must be rank 3, but got rank "+"".concat(i.rank,".")),S(s==="NHWC",()=>"Error in dilation2d: Only NHWC is currently supported, "+"but got dataFormat of ".concat(s));let p=a,c=!1;a.rank===3&&(p=F(a,[1,a.shape[0],a.shape[1],a.shape[2]]),c=!0),S(p.shape[3]===i.shape[2],()=>"Error in dilation2d:  input and filter must have the same depth: ".concat(p.shape[3]," vs ").concat(i.shape[2]));let l={x:p,filter:i},u={strides:e,pad:o,dilations:n},m=T.runKernel(la,l,u);return c?F(m,[m.shape[1],m.shape[2],m.shape[3]]):m}var Ef=N({dilation2d_:NT});var Vr={};Et(Vr,{assertAndGetBroadcastShape:()=>wt,getBroadcastDims:()=>Af,getReductionAxes:()=>Bi});/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Af(r,t){let e=r.length,o=[];for(let n=0;n<e;n++){let s=e-1-n,a=r[s]||1;(t[t.length-1-n]||1)>1&&a===1&&o.unshift(s)}return o}function Bi(r,t){let e=[];for(let o=0;o<t.length;o++){let n=r[r.length-o-1],s=t.length-o-1,a=t[s];(n==null||n===1&&a>1)&&e.unshift(s)}return e}function wt(r,t){let e=Math.max(r.length,t.length),o=new Array(e);for(let n=0;n<e;n++){let s=r[r.length-n-1];s==null&&(s=1);let a=t[t.length-n-1];if(a==null&&(a=1),s===1)o[e-n-1]=a;else if(a===1)o[e-n-1]=s;else if(s!==a){let i="Operands could not be broadcast together with shapes "+"".concat(r," and ").concat(t,".");throw Error(i)}else o[e-n-1]=s}return o}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function wT(r,t){let e=y(r,"a","equal","string_or_numeric"),o=y(t,"b","equal","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Tn,n)}var Vi=N({equal_:wT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function TT(r,t,e){let o=y(t,"a","where"),n=y(e,"b","where"),s=y(r,"condition","where","bool"),a=wt(wt(s.shape,o.shape),n.shape),i=Pr(s,a),p=Pr(o,a),c=Pr(n,a),l={condition:i,t:p,e:c};return T.runKernel(Xa,l)}var $e=N({where_:TT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ST(r){let e={x:y(r,"x","zerosLike")};return T.runKernel(di,e)}var Ht=N({zerosLike_:ST});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function IT(r,t){let e=y(r,"a","div"),o=y(t,"b","div");[e,o]=lt(e,o);let n=gt(e,o),s=Ht(n),a=Vi(o,s);return $e(a,s,n)}var $f=N({divNoNan_:IT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function kT(r,t){let e=y(r,"t1","dot"),o=y(t,"t2","dot");S((e.rank===1||e.rank===2)&&(o.rank===1||o.rank===2),()=>"Error in dot: inputs must all be rank 1 or 2, but got ranks "+"".concat(e.rank," and ").concat(o.rank,"."));let n=e.rank===1?e.size:e.shape[1],s=o.rank===1?o.size:o.shape[0];if(S(n===s,()=>"Error in dot: inner dimensions of inputs must match, but got "+"".concat(n," and ").concat(s,".")),e.rank===1&&o.rank===1){let a=F(e,[1,-1]),i=F(o,[-1,1]),p=St(a,i);return F(p,[])}else if(e.rank===1&&o.rank===2){let a=F(e,[1,-1]),i=F(o,[o.shape[0],o.shape[1]]),p=St(a,i);return F(p,[p.size])}else if(e.rank===2&&o.rank===1){let a=F(o,[-1,1]),i=St(e,a);return F(i,[i.size])}else{let a=F(o,[o.shape[0],o.shape[1]]);return St(e,a)}}var Cf=N({dot_:kT});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function vT(r,...t){let e=t.map((n,s)=>y(n,"tensors".concat(s),"einsum")),o={equation:r};return T.runKernel(ua,e,o)}var zr=N({einsum_:vT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ET(r){let e={x:y(r,"x","elu","float32")};return T.runKernel("Elu",e)}var zi=N({elu_:ET});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function AT(r,t){let e=y(r,"x","ensureShape","string_or_numeric");if(!pc(e.shape,t))throw new Error("EnsureShape: Shape of tensor ".concat(e.shape," is not compatible with expected shape ").concat(t));return r}var Df=N({ensureShape_:AT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $T(r){let t=y(r,"x","erf");S(t.dtype==="int32"||t.dtype==="float32",()=>"Input dtype must be `int32` or `float32`."),t.dtype==="int32"&&(t=Tt(t,"float32"));let e={x:t};return T.runKernel("Erf",e)}var Ff=N({erf_:$T});/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function tl(r,t){for(let e=0;e<r.length;++e)if(r[r.length-e-1]!==t-1-e)return!1;return!0}function _f(r,t,e){let o=r.length+t.length,n=[],s=0,a=0;for(let i=0;i<o;i++)e.indexOf(i)===-1?n.push(r[s++]):n.push(t[a++]);return n}function CT(r,t){let e=[],o=r.length;for(let s=0;s<o;s++)t.indexOf(s)===-1&&e.push(r[s]);let n=t.map(s=>r[s]);return[e,n]}function br(r,t){let e=t.map(o=>1);return _f(r,e,t)}function DT(r,t,e){S(tl(t,e),()=>"".concat(r," supports only inner-most axes for now. ")+"Got axes ".concat(t," and rank-").concat(e," input."))}function FT(r,t){if(tl(r,t))return null;let e=[];for(let o=0;o<t;++o)r.indexOf(o)===-1&&e.push(o);return r.forEach(o=>e.push(o)),e}function _T(r){return r.map((t,e)=>[e,t]).sort((t,e)=>t[1]-e[1]).map(t=>t[0])}function OT(r,t){let e=[];for(let o=t-r;o<t;++o)e.push(o);return e}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function MT(r,t=null,e=!1){let n={x:y(r,"x","max")},s={reductionIndices:t,keepDims:e};return T.runKernel("Max",n,s)}var nr=N({max_:MT});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function PT(r,t=null,e=!1){let n={x:y(r,"x","min")},s={axis:t,keepDims:e};return T.runKernel("Min",n,s)}var hs=N({min_:PT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function BT(r,t){let e=y(r,"base","pow"),o=y(t,"exp","pow");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel("Pow",n)}var Nr=N({pow_:BT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function at(r,t){if((ne(r)&&t!=="string"||Array.isArray(r))&&t!=="complex64")throw new Error("Error creating a new Scalar: value must be a primitive (number|boolean|string)");if(t==="string"&&ne(r)&&!(r instanceof Uint8Array))throw new Error("When making a scalar from encoded string, the value must be `Uint8Array`.");return ie(r,[],[],t)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function VT(r){let e={x:y(r,"x","sqrt","float32")};return T.runKernel(Zn,e)}var he=N({sqrt_:VT});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zT(r){let t=y(r,"x","square"),e={};return T.runKernel("Square",{x:t},e)}var Zt=N({square_:zT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function LT(r,t=null,e=!1){let o=y(r,"x","sum");o.dtype==="bool"&&(o=Tt(o,"int32"));let n={x:o},s={axis:t,keepDims:e};return T.runKernel("Sum",n,s)}var It=N({sum_:LT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function GT(r,t="euclidean",e=null,o=!1){r=y(r,"x","norm");let n=Pf(r,t,e),s=n.shape;if(o){let a=Cr(e,r.shape);s=br(n.shape,a)}return F(n,s)}function Pf(r,t,e=null){if(r.rank===0)return Yt(r);if(r.rank!==1&&e===null)return Pf(F(r,[-1]),t,e);if(r.rank===1||typeof e=="number"||Array.isArray(e)&&e.length===1){if(t===1)return It(Yt(r),e);if(t===1/0)return nr(Yt(r),e);if(t===-1/0)return hs(Yt(r),e);if(t==="euclidean"||t===2)return he(It(Nr(Yt(r),at(2,"int32")),e));throw new Error("Error in norm: invalid ord value: ".concat(t))}if(Array.isArray(e)&&e.length===2){if(t===1)return nr(It(Yt(r),e[0]),e[1]-1);if(t===1/0)return nr(It(Yt(r),e[1]),e[0]);if(t===-1/0)return hs(It(Yt(r),e[1]),e[0]);if(t==="fro"||t==="euclidean")return he(It(Zt(r),e));throw new Error("Error in norm: invalid ord value: ".concat(t))}throw new Error("Error in norm: invalid axis: ".concat(e))}var po=N({norm_:GT});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function WT(r,t=null,e=!1){return po(r,"euclidean",t,e)}var Bf=N({euclideanNorm_:WT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function qT(r){let e={x:y(r,"x","exp")};return T.runKernel("Exp",e)}var Me=N({exp_:qT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function HT(r,t=0){let e=y(r,"x","expandDims","string_or_numeric");S(t<=e.rank,()=>"Axis must be <= rank of the tensor");let o={input:e},n={dim:t};return T.runKernel(ma,o,n)}var Ke=N({expandDims_:HT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function UT(r){let e={x:y(r,"x","expm1")};return T.runKernel(Sn,e)}var Vf=N({expm1_:UT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function KT(r,t){let e=y(r,"x","tile","string_or_numeric");S(e.rank===t.length,()=>"Error in transpose: rank of input ".concat(e.rank," ")+"must match length of reps ".concat(t,"."));let o={x:e},n={reps:t};return T.runKernel(Do,o,n)}var Lr=N({tile_:KT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function jT(r,t,e,o="float32"){t==null&&(t=r);let n=et([r,t],o),s=r<=t?r:t;for(let i=0;i<s;++i)n.set(1,i,i);let a=F(n.toTensor(),[r,t]);if(e==null)return a;if(e.length===1)return Lr(Ke(a,0),[e[0],1,1]);if(e.length===2)return Lr(Ke(Ke(a,0),0),[e[0],e[1],1,1]);if(e.length===3)return Lr(Ke(Ke(Ke(a,0),0),0),[e[0],e[1],e[2],1,1]);throw new Error("eye() currently supports only 1D and 2D "+"batchShapes, but received ".concat(e.length,"D."))}var Li=N({eye_:jT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function XT(r){let e={x:y(r,"x","floor","float32")};return T.runKernel(In,e)}var Gi=N({floor_:XT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function YT(r,t,e=0,o=0){let n=y(r,"x","gather"),s=y(t,"indices","gather","int32"),a={x:n,indices:s},i={axis:e,batchDims:o};return T.runKernel(ga,a,i)}var Wi=N({gather_:YT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ZT(r,t){let e=y(r,"a","greater","string_or_numeric"),o=y(t,"b","greater","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(vn,n)}var co=N({greater_:ZT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function JT(r,t){let e=y(r,"a","greaterEqual","string_or_numeric"),o=y(t,"b","greaterEqual","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(En,n)}var qi=N({greaterEqual_:JT});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function QT(r){let e={input:y(r,"input","imag")};return T.runKernel(ba,e)}var Gr=N({imag_:QT});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function tS(r){let e={x:y(r,"x","isFinite")};return T.runKernel(An,e)}var zf=N({isFinite_:tS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function eS(r){let e={x:y(r,"x","isInf")};return T.runKernel($n,e)}var Lf=N({isInf_:eS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function rS(r){let e={x:y(r,"x","isNaN")};return T.runKernel(Cn,e)}var Gf=N({isNaN_:rS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function oS(r,t=.2){let o={x:y(r,"x","leakyRelu")},n={alpha:t};return T.runKernel(Na,o,n)}var Hi=N({leakyRelu_:oS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function nS(r,t){let e=y(r,"a","less","string_or_numeric"),o=y(t,"b","less","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Dn,n)}var gs=N({less_:nS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sS(r,t){let e=y(r,"a","lessEqual","string_or_numeric"),o=y(t,"b","lessEqual","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Fn,n)}var qo=N({lessEqual_:sS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Wf(r,t,e){if(e<=0)throw new Error("The number of values should be positive.");let o={start:r,stop:t,num:e};return T.runKernel(wa,{},o)}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function aS(r,t=5,e=1,o=1,n=.5){let s=y(r,"x","localResponseNormalization");S(s.rank===4||s.rank===3,()=>"Error in localResponseNormalization: x must be rank 3 or 4 but got\n               rank ".concat(s.rank,".")),S(dr(t),()=>"Error in localResponseNormalization: depthRadius must be an "+"integer but got depthRadius ".concat(t,"."));let a=s,i=!1;s.rank===3&&(i=!0,a=F(s,[1,s.shape[0],s.shape[1],s.shape[2]]));let p={x:a},c={depthRadius:t,bias:e,alpha:o,beta:n},l=T.runKernel("LRN",p,c);return i?F(l,[l.shape[1],l.shape[2],l.shape[3]]):l}var Hf=N({localResponseNormalization_:aS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function iS(r){let e={x:y(r,"x","log","float32")};return T.runKernel("Log",e)}var wr=N({log_:iS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function pS(r){let e={x:y(r,"x","log1p")};return T.runKernel(_n,e)}var Ui=N({log1p_:pS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Uf(r,t){S(vo(r),()=>"The f passed in variableGrads(f) must be a function"),S(t==null||Array.isArray(t)&&t.every(c=>c instanceof gr),()=>"The varList passed in variableGrads(f, varList) must be an array of variables");let e=t!=null;if(!e){t=[];for(let c in T.registeredVariables)t.push(T.registeredVariables[c])}let o=e?t.filter(c=>!c.trainable):null,n=t.length;t=t.filter(c=>c.trainable),S(t.length>0,()=>"variableGrads() expects at least one of the input variables to "+"be trainable, but none of the ".concat(n," variables is ")+"trainable.");let s=!0,{value:a,grads:i}=T.gradients(r,t,null,s);S(i.some(c=>c!=null),()=>"Cannot find a connection between any variable and the result of the loss function y=f(x). Please make sure the operations that use variables are inside the function f passed to minimize()."),S(a.rank===0,()=>"The f passed in variableGrads(f) must return a scalar, but it "+"returned a rank-".concat(a.rank," tensor"));let p={};return t.forEach((c,l)=>{i[l]!=null&&(p[c.name]=i[l])}),o?.forEach(c=>p[c.name]=null),{value:a,grads:p}}function ge(r){return T.customGrad(r)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function cS(r){let e={x:y(r,"x","neg")};return T.runKernel("Neg",e)}var ee=N({neg_:cS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lS(r){let e={x:y(r,"x","softplus")};return T.runKernel(Yn,e)}var Ki=N({softplus_:lS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function uS(r){let t=y(r,"x","logSigmoid");return ge(o=>({value:ee(Ki(ee(o))),gradFunc:a=>H(a,rr(ee(o)))}))(t)}var jf=N({logSigmoid_:uS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mS(r,t){let e=y(r,"a","sub"),o=y(t,"b","sub");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel("Sub",n)}var st=N({sub_:mS});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fS(r,t=-1){let e=y(r,"logits","logSoftmax");if(t===-1&&(t=e.rank-1),t!==e.rank-1)throw Error("Log Softmax along a non-last dimension is not yet supported. "+"Logits was rank ".concat(e.rank," and axis was ").concat(t));return ge((n,s)=>{let i=nr(n,t,!0),p=st(n,i),c=st(Tt(p,"float32"),wr(It(Me(p),t,!0)));return s([c]),{value:c,gradFunc:(u,m)=>{let[f]=m,h=!0,x=Me(f);return st(u,H(It(u,t,h),x))}}})(e)}var Xf=N({logSoftmax_:fS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dS(r,t=null,e=!1){let o=y(r,"x","logSumExp"),n=Cr(t,o.shape),s=nr(o,n,!0),a=st(o,s),i=Me(a),p=It(i,n),c=wr(p),l=Q(F(s,c.shape),c);if(e){let u=br(l.shape,n);return F(l,u)}return l}var ji=N({logSumExp_:dS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hS(r,t){let e=y(r,"a","logicalAnd","bool"),o=y(t,"b","logicalAnd","bool");wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(On,n)}var lo=N({logicalAnd_:hS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function gS(r){let e={x:y(r,"x","logicalNot","bool")};return T.runKernel(Rn,e)}var Xi=N({logicalNot_:gS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yS(r,t){let e=y(r,"a","logicalOr","bool"),o=y(t,"b","logicalOr","bool");wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Mn,n)}var Yi=N({logicalOr_:yS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xS(r,t){let e=y(r,"a","logicalXor","bool"),o=y(t,"b","logicalXor","bool");return wt(e.shape,o.shape),lo(Yi(r,t),Xi(lo(r,t)))}var Yf=N({logicalXor_:xS});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Zi=2147483648;function bS(r,t,e="left"){let o=y(r,"sortedSequence","searchSorted"),n=y(t,"values","searchSorted"),s=o.shape[o.shape.length-1],a=n.shape[n.shape.length-1],i=F(o,[-1,s]),p=F(n,[-1,a]);if(i.rank<2)throw new Error("Sorted input argument must be at least 2-dimensional");if(i.shape[0]!==p.shape[0])throw new Error("Leading dimension of 'sortedSequence' and 'values' must match.");if(ut(p.shape)>=Zi)throw new Error("values tensor size must less than ".concat(Zi));if(i.shape[1]>=Zi)throw new Error("trailing dim_size must less than ".concat(Zi," for int32 output type, was ").concat(i.shape[1]));let c={sortedSequence:i,values:p},l={side:e};return T.runKernel(ja,c,l)}var ys=N({searchSorted_:bS});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Zf(r,t){return ys(r,t,"left")}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function NS(r,t,e,o,n){let s=y(r,"x","maxPool"),a=1,i=s,p=!1;s.rank===3&&(p=!0,i=F(s,[1,s.shape[0],s.shape[1],s.shape[2]])),S(i.rank===4,()=>"Error in maxPool: input must be rank 4 but got rank ".concat(i.rank,".")),S(se(e,a),()=>"Error in maxPool: Either strides or dilations must be 1. "+"Got strides ".concat(e," and dilations '").concat(a,"'")),Wt("maxPool",o,n);let c={x:i},l={filterSize:t,strides:e,pad:o,dimRoundingMode:n},u=T.runKernel(Ta,c,l);return p?F(u,[u.shape[1],u.shape[2],u.shape[3]]):u}var Ji=N({maxPool_:NS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function wS(r,t=[1,1,1],e,o,n,s="NDHWC"){let a=y(r,"x","maxPool3d"),i=a,p=!1;a.rank===4&&(p=!0,i=F(a,[1,a.shape[0],a.shape[1],a.shape[2],a.shape[3]])),S(i.rank===5,()=>"Error in maxPool3d: x must be rank 5 but got rank ".concat(i.rank,".")),S(s==="NDHWC",()=>"Error in maxPool3d: Only NDHWC is currently supported, "+"but got dataFormat of ".concat(s)),Wt("maxPool3d",o,n);let c={x:i},l={filterSize:t,strides:e,pad:o,dimRoundingMode:n,dataFormat:s},u=T.runKernel(Sa,c,l);return p?F(u,[u.shape[1],u.shape[2],u.shape[3],u.shape[4]]):u}var Jf=N({maxPool3d_:wS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function TS(r,t,e,o,n=!1){let a={x:y(r,"x","maxPoolWithArgmax")},i={filterSize:t,strides:e,pad:o,includeBatchInIndex:n},p=T.runKernel(Ia,a,i);return{result:p[0],indexes:p[1]}}var Qf=N({maxPoolWithArgmax_:TS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function SS(r,t){let e=y(r,"a","maximum"),o=y(t,"b","maximum");[e,o]=lt(e,o),e.dtype==="bool"&&(e=Tt(e,"int32"),o=Tt(o,"int32")),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Pn,n)}var Qi=N({maximum_:SS});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function IS(r,t=null,e=!1){let n={x:y(r,"x","mean")},s={axis:t,keepDims:e};return T.runKernel(ka,n,s)}var uo=N({mean_:IS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sr(r,t="float32"){if(Dt(r),t==="complex64"){let o=sr(r,"float32"),n=sr(r,"float32");return fe(o,n)}let e=Ao(ut(r),t);return T.makeTensor(e,r,t)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ar(r,t="float32"){if(Dt(r),t==="complex64"){let o=ar(r,"float32"),n=sr(r,"float32");return fe(o,n)}let e=an(ut(r),t);return T.makeTensor(e,r,t)}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function td(r,t,{indexing:e="xy"}={}){if(e!=="xy"&&e!=="ij")throw new TypeError("".concat(e," is not a valid third argument to meshgrid"));if(r===void 0)return[];let o=y(r,"x","meshgrid",r instanceof Bt?r.dtype:"float32");if(t===void 0)return[o];let n=y(t,"y","meshgrid",t instanceof Bt?t.dtype:"float32"),s=ut(o.shape),a=ut(n.shape);return e==="xy"?(o=F(o,[1,-1]),n=F(n,[-1,1]),[St(ar([a,1],o.dtype),o),St(n,ar([1,s],n.dtype))]):(o=F(o,[-1,1]),n=F(n,[1,-1]),[St(o,ar([1,a],o.dtype)),St(ar([s,1],n.dtype),n)])}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function kS(r,t){let e=y(r,"a","minimum"),o=y(t,"b","minimum");[e,o]=lt(e,o),e.dtype==="bool"&&(e=Tt(e,"int32"),o=Tt(o,"int32")),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(Bn,n)}var mo=N({minimum_:kS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function vS(r,t,e){S(e==="reflect"||e==="symmetric",()=>"Invalid mode. Mode must be either reflect or symmetric. "+"Got ".concat(e,"."));let o=y(r,"x","mirrorPad");if(o.rank===0)throw new Error("mirrorPad(scalar) is not defined. Pass non-scalar to mirrorPad");S(t.length===o.rank,()=>"Padding doesn't match input. Must be ".concat(o.rank,". ")+"Got ".concat(t.length,"."));let n=e==="reflect"?1:0;for(let i=0;i<o.rank;i++)S(t[i].length===2,()=>"Invalid number of paddings. Must be length of 2 each."),S(t[i][0]>=0&&t[i][0]<=o.shape[i]-n&&t[i][1]>=0&&t[i][1]<=o.shape[i]-n,()=>"Padding in dimension ".concat(i," cannot be greater than or equal ")+"to ".concat(o.shape[i]-n," or less than 0 for input of ")+"shape ".concat(o.shape));let s={paddings:t,mode:e},a={x:o};return T.runKernel(va,a,s)}var ed=N({mirrorPad_:vS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ES(r,t){let e=y(r,"a","mod"),o=y(t,"b","mod");[e,o]=lt(e,o);let n={a:e,b:o};return T.runKernel("Mod",n)}var rd=N({mod_:ES});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function AS(r,t=null,e=!1){r=y(r,"x","moments");let o=Cr(t,r.shape),n=uo(r,o,e),s=n.shape;e||(s=br(n.shape,o));let a=Zt(st(Tt(r,"float32"),F(n,s))),i=uo(a,o,e);return{mean:n,variance:i}}var od=N({moments_:AS});function $S(r,t,e,o){let n=y(t,"data","multiRNNCell"),s=no(e,"c","multiRNNCell"),a=no(o,"h","multiRNNCell"),i=n,p=[];for(let u=0;u<r.length;u++){let m=r[u](i,s[u],a[u]);p.push(m[0]),p.push(m[1]),i=m[1]}let c=[],l=[];for(let u=0;u<p.length;u+=2)c.push(p[u]),l.push(p[u+1]);return[c,l]}var nd=N({multiRNNCell_:$S});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function CS(r,t,e,o=!1){let n=y(r,"logits","multinomial"),s=n.size,a=n.rank;if(s<2)throw new Error("Error in multinomial: you need at least 2 outcomes, but got "+"".concat(s,"."));if(a>2)throw new Error("Rank of probabilities must be 1 or 2, but is ".concat(a));e=e||Math.random();let p={logits:a===1?F(n,[1,-1]):n},c={numSamples:t,seed:e,normalized:o},l=T.runKernel(Ea,p,c);return a===1?F(l,[l.size]):l}var sd=N({multinomial_:CS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function DS(r,t){let e=y(r,"a","notEqual","string_or_numeric"),o=y(t,"b","notEqual","string_or_numeric");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o};return T.runKernel(zn,n)}var tp=N({notEqual_:DS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function FS(r,t,e=1,o=0,n="int32"){if(t<2)throw new Error("Error in oneHot: depth must be >=2, but it is ".concat(t));let a={indices:y(r,"indices","oneHot","int32")},i={dtype:n,depth:t,onValue:e,offValue:o};return T.runKernel(Fa,a,i)}var ad=N({oneHot_:FS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _S(r){let e={x:y(r,"x","onesLike")};return T.runKernel(Da,e)}var id=N({onesLike_:_S});function OS(r,t){let e=y(r,"v1","outerProduct"),o=y(t,"v2","outerProduct");S(e.rank===1&&o.rank===1,()=>"Error in outerProduct: inputs must be rank 1, but got ranks "+"".concat(e.rank," and ").concat(o.rank,"."));let n=F(e,[-1,1]),s=F(o,[1,-1]);return St(n,s)}var pd=N({outerProduct_:OS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function RS(r,t,e=0){let o=y(r,"x","pad");if(o.rank===0)throw new Error("pad(scalar) is not defined. Pass non-scalar to pad");let n={paddings:t,constantValue:e},s={x:o};return T.runKernel(Oa,s,n)}var ir=N({pad_:RS});function MS(r,t,e=0){return S(t.length===2,()=>"Invalid number of paddings. Must be length of 2."),ir(r,[t],e)}var cd=N({pad1d_:MS});function PS(r,t,e=0){return S(t.length===2&&t[0].length===2&&t[1].length===2,()=>"Invalid number of paddings. Must be length of 2 each."),ir(r,t,e)}var ld=N({pad2d_:PS});function BS(r,t,e=0){return S(t.length===3&&t[0].length===2&&t[1].length===2&&t[2].length===2,()=>"Invalid number of paddings. Must be length of 2 each."),ir(r,t,e)}var ud=N({pad3d_:BS});function VS(r,t,e=0){return S(t.length===4&&t[0].length===2&&t[1].length===2&&t[2].length===2&&t[3].length===2,()=>"Invalid number of paddings. Must be length of 2 each."),ir(r,t,e)}var md=N({pad4d_:VS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zS(r,t,e){let o=y(r,"x","spaceToBatchND");S(o.rank>=1+t.length,()=>"input rank ".concat(o.rank," should be > than [blockShape] ").concat(t.length)),S(e.length===t.length,()=>"paddings.shape[0] ".concat(e.length," must be equal to [blockShape] ").concat(t.length)),S(o.shape.reduce((a,i,p)=>p>0&&p<=t.length?a&&(i+e[p-1][0]+e[p-1][1])%t[p-1]===0:a,!0),()=>"input spatial dimensions ".concat(o.shape.slice(1)," with paddings ").concat(e.toString()," must be divisible by blockShapes ").concat(t.toString()));let n={x:o},s={blockShape:t,paddings:e};return T.runKernel(Za,n,s)}var ep=N({spaceToBatchND_:zS});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function LS(r,t,e,o,n,s,a){n==null&&(n=[1,1]),s==null&&(s=1),o===0&&(o="valid");let i=y(r,"x","maxPool"),p=i,c=!1;i.rank===3&&(c=!0,p=F(i,[1,i.shape[0],i.shape[1],i.shape[2]])),S(se(s,n),()=>"Error in pool: Either strides or dilations must be 1. "+"Got strides ".concat(s," and dilations '").concat(n,"'"));let l=Xc(p.shape,t,s,n,o),u=[l.dilationHeight,l.dilationWidth],m;o==="same"?m=WS([l.filterHeight,l.filterWidth],u):m=[[0,0],[0,0]];let f=u[0]===1&&u[1]===1,[h,x]=GS([l.inHeight,l.inWidth],u,m),d=f?o:"valid",b=f?p:ep(p,u,h),I=(e==="avg"?()=>Oi(b,t,s,d,a):()=>Ji(b,t,s,d,a))(),v=f?I:Ri(I,u,x);return c?F(v,[v.shape[1],v.shape[2],v.shape[3]]):v}function GS(r,t,e){let o=e.map(l=>l[0]),n=e.map(l=>l[1]),s=r.concat(o,n),a=t.map((l,u)=>(l-s[u]%l)%l),i=n.map((l,u)=>l+a[u]),p=t.map((l,u)=>[o[u],i[u]]),c=t.map((l,u)=>[0,a[u]]);return[p,c]}function WS(r,t){let o=r.map((a,i)=>a+(a-1)*(t[i]-1)).map(a=>a-1),n=o.map(a=>Math.floor(a/2)),s=o.map((a,i)=>a-n[i]);return o.map((a,i)=>[n[i],s[i]])}var fd=N({pool_:LS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function qS(r,t){let e=y(r,"x","prelu"),o=y(t,"alpha","prelu"),n={x:e,alpha:o};return T.runKernel(Ra,n)}var rp=N({prelu_:qS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function HS(r,t=null,e=!1){let o=y(r,"x","prod");o.dtype==="bool"&&(o=Tt(o,"int32"));let n={x:o},s={axis:t,keepDims:e};return T.runKernel(Ma,n,s)}var dd=N({prod_:HS});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function US(r,t,e,o){let n=r.map((l,u)=>y(l,"tensors".concat(u),"raggedGather","int32")),s=y(t,"paramsDenseValues","raggedGather"),a=y(e,"indices","raggedGather","int32"),i={paramsNestedSplits:n,paramsDenseValues:s,indices:a},p={outputRaggedRank:o},c=T.runKernel(Pa,i,p);return{outputNestedSplits:c.slice(0,c.length-1),outputDenseValues:c[c.length-1]}}var hd=N({raggedGather_:US});/**
 * @license
 * Copyright 2022 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function KS(r,t,e){let o=y(r,"starts","raggedRange"),n=y(t,"limits","raggedRange",o.dtype),s=y(e,"deltas","raggedRange",o.dtype),a={starts:o,limits:n,deltas:s},i=T.runKernel(Ba,a);return{rtNestedSplits:i[0],rtDenseValues:i[1]}}var gd=N({raggedRange_:KS});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function jS(r,t,e,o,n){let s=y(r,"shape","raggedTensorToTensor","int32"),a=y(t,"values","raggedTensorToTensor"),i=y(e,"defaultValue","raggedTensorToTensor",a.dtype),p=o.map((u,m)=>y(u,"tensors".concat(m),"raggedTensorToTensor","int32")),c={shape:s,values:a,defaultValue:i,rowPartitionTensors:p},l={rowPartitionTypes:n};return T.runKernel(Va,c,l)}var yd=N({raggedTensorToTensor_:jS});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function XS(r,t,e){Dt(r);let o=ut(r),n=null;if(e==null||e==="float32")n=new Float32Array(o);else if(e==="int32")n=new Int32Array(o);else if(e==="bool")n=new Uint8Array(o);else throw new Error("Unknown data type ".concat(e));for(let s=0;s<o;s++)n[s]=t();return T.makeTensor(n,r,e)}var xd=N({rand_:XS});var ap=ic(ml());/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ho=class{constructor(t,e,o,n,s){this.mean=t,this.stdDev=e,this.dtype=o,this.nextVal=NaN,this.truncated=n,this.truncated&&(this.upper=this.mean+this.stdDev*2,this.lower=this.mean-this.stdDev*2);let a=s||Math.random();this.random=ap.alea(a.toString())}nextValue(){if(!isNaN(this.nextVal)){let n=this.nextVal;return this.nextVal=NaN,n}let t,e,o=!1;for(;!o;){let n,s,a;do n=2*this.random()-1,s=2*this.random()-1,a=n*n+s*s;while(a>=1||a===0);let i=Math.sqrt(-2*Math.log(a)/a);t=this.mean+this.stdDev*n*i,e=this.mean+this.stdDev*s*i,(!this.truncated||this.isValidTruncated(t))&&(o=!0)}return(!this.truncated||this.isValidTruncated(e))&&(this.nextVal=this.convertValue(e)),this.convertValue(t)}convertValue(t){return this.dtype==null||this.dtype==="float32"?t:Math.round(t)}isValidTruncated(t){return t<=this.upper&&t>=this.lower}},np=class{constructor(t,e,o,n){this.alpha=t,this.beta=1/e,this.dtype=o;let s=n||Math.random();this.randu=ap.alea(s.toString()),this.randn=new ho(0,1,o,!1,this.randu()),t<1?this.d=t+2/3:this.d=t-1/3,this.c=1/Math.sqrt(9*this.d)}nextValue(){let t,e,o,n,s,a;for(;;){do n=this.randn.nextValue(),a=1+this.c*n;while(a<=0);if(a*=a*a,t=n*n,e=1-.331*t*t,o=.5*t+this.d*(1-a+Math.log(a)),s=this.randu(),s<e||Math.log(s)<o)break}return a=1/this.beta*this.d*a,this.alpha<1&&(a*=Math.pow(this.randu(),1/this.alpha)),this.convertValue(a)}convertValue(t){return this.dtype==="float32"?t:Math.round(t)}},sp=class{constructor(t=0,e=1,o,n){if(this.canReturnFloat=()=>this.dtype==null||this.dtype==="float32",this.min=t,this.range=e-t,this.dtype=o,n==null&&(n=Math.random()),typeof n=="number"&&(n=n.toString()),!this.canReturnFloat()&&this.range<=1)throw new Error("The difference between ".concat(t," - ").concat(e," <= 1 and dtype is not float"));this.random=ap.alea(n)}convertValue(t){return this.canReturnFloat()?t:Math.round(t)}nextValue(){return this.convertValue(this.min+this.range*this.random())}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function rI(r,t,e=1,o="float32",n){if(Dt(r),e==null&&(e=1),o==null&&(o="float32"),o!=="float32"&&o!=="int32")throw new Error("Unsupported data type ".concat(o));let s=new np(t,e,o,n),a=et(r,o);for(let i=0;i<a.values.length;i++)a.values[i]=s.nextValue();return a.toTensor()}var Rd=N({randomGamma_:rI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function oI(r,t=0,e=1,o,n){if(Dt(r),o!=null&&o==="bool")throw new Error("Unsupported data type ".concat(o));let s=new ho(t,e,o,!1,n),a=et(r,o);for(let i=0;i<a.values.length;i++)a.values[i]=s.nextValue();return a.toTensor()}var ip=N({randomNormal_:oI});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function nI(r,t,e){if(t!=null&&t==="bool")throw new Error("Unsupported data type ".concat(t));return ip(r,0,1,t,e)}var Md=N({randomStandardNormal_:nI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sI(r,t=0,e=1,o="float32",n){Dt(r);let s=et(r,o),a=new sp(t,e,null,n);for(let i=0;i<s.values.length;i++)s.values[i]=a.nextValue();return s.toTensor()}var Ho=N({randomUniform_:sI});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function aI(r,t,e,o){return Ho(r,t,e,"int32",o)}var Pd=N({randomUniformInt_:aI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Wr(r,t,e=1,o="float32"){if(e===0)throw new Error("Cannot have a step of zero");let n={start:r,stop:t,step:e,dtype:o};return T.runKernel(za,{},n)}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function iI(r){let e={input:y(r,"input","real")};return T.runKernel(La,e)}var Tr=N({real_:iI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function pI(r){let e={x:y(r,"x","reciprocal")};return T.runKernel(Ln,e)}var Bd=N({reciprocal_:pI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function cI(r){let e={x:y(r,"x","relu")};return T.runKernel(Gn,e)}var qr=N({relu_:cI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lI(r){let e={x:y(r,"x","relu6")};return T.runKernel(Wn,e)}var pp=N({relu6_:lI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function uI(r,t){let o={x:y(r,"x","reverse")},n={dims:t};return T.runKernel(Ha,o,n)}var Ce=N({reverse_:uI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mI(r){let t=y(r,"x","reverse");return S(t.rank===1,()=>"Error in reverse1D: x must be rank 1 but got rank ".concat(t.rank,".")),Ce(t,0)}var Vd=N({reverse1d_:mI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fI(r,t){let e=y(r,"x","reverse");return S(e.rank===2,()=>"Error in reverse2D: x must be rank 2 but got rank ".concat(e.rank,".")),Ce(e,t)}var zd=N({reverse2d_:fI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dI(r,t){let e=y(r,"x","reverse");return S(e.rank===3,()=>"Error in reverse3D: x must be rank 3 but got rank ".concat(e.rank,".")),Ce(e,t)}var Ld=N({reverse3d_:dI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hI(r,t){let e=y(r,"x","reverse");return S(e.rank===4,()=>"Error in reverse4D: x must be rank 4 but got rank ".concat(e.rank,".")),Ce(e,t)}var Gd=N({reverse4d_:hI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function gI(r){let e={x:y(r,"x","round")};return T.runKernel(qn,e)}var cp=N({round_:gI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yI(r){let e={x:y(r,"x","rsqrt","float32")};return T.runKernel(Hn,e)}var Wd=N({rsqrt_:yI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xI(r){let e={x:y(r,"x","selu")};return T.runKernel(Un,e)}var qd=N({selu_:xI});function bI(r,t,e,o,n,s=[1,1],a="NHWC"){let i=y(r,"x","separableConv2d"),p=y(t,"depthwiseFilter","separableConv2d"),c=y(e,"pointwiseFilter","separableConv2d"),l=i,u=!1;if(i.rank===3&&(u=!0,l=F(i,[1,i.shape[0],i.shape[1],i.shape[2]])),a==="NCHW")throw new Error("separableConv2d currently does not support dataFormat NCHW; only NHWC is supported");S(l.rank===4,()=>"Error in separableConv2d: input must be rank 4, but got "+"rank ".concat(l.rank,".")),S(p.rank===4,()=>"Error in separableConv2d: depthwise filter must be rank 4, but "+"got rank ".concat(p.rank,".")),S(c.rank===4,()=>"Error in separableConv2d: pointwise filter must be rank 4, but "+"got rank ".concat(p.rank,".")),S(c.shape[0]===1,()=>"Error in separableConv2d: the first dimension of pointwise filter "+" must be 1, but got ".concat(c.shape[0],".")),S(c.shape[1]===1,()=>"Error in separableConv2d: the second dimension of pointwise "+"filter must be 1, but got ".concat(c.shape[1],"."));let m=p.shape[2],f=p.shape[3];S(c.shape[2]===m*f,()=>"Error in separableConv2d: the third dimension of pointwise filter "+"must be ".concat(m*f,", ")+"but got ".concat(c.shape[2],"."));let h=Wo(l,p,o,n,a,s),d=Br(h,c,1,"valid",a);return u?F(d,[d.shape[1],d.shape[2],d.shape[3]]):d}var Hd=N({separableConv2d_:bI});/**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function NI(r,t){let e=y(r,"x","setdiff1d"),o=y(t,"y","setdiff1d");S(e.dtype===o.dtype,()=>"x and y should have the same dtype, but got x (".concat(e.dtype,") and y (").concat(o.dtype,").")),S(e.rank===1,()=>"x should be 1D tensor, but got x (".concat(e.shape,").")),S(o.rank===1,()=>"y should be 1D tensor, but got y (".concat(o.shape,")."));let n=await e.data(),s=await o.data(),a=new Set(s),i=0;for(let l=0;l<n.length;l++)a.has(n[l])||i++;let p=new Nt([i],e.dtype),c=new Nt([i],"int32");for(let l=0,u=0;l<n.length;l++)a.has(n[l])||(p.values[u]=n[l],c.values[u]=l,u++);return[p.toTensor(),c.toTensor()]}var Ud=NI;/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function wI(r){let e={x:y(r,"x","sign")};return T.runKernel(jn,e)}var Kd=N({sign_:wI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function TI(r){let e={x:y(r,"x","sin","float32")};return T.runKernel("Sin",e)}var jd=N({sin_:TI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function SI(r){let e={x:y(r,"x","sinh")};return T.runKernel(Kn,e)}var Xd=N({sinh_:SI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function II(r,t,e){let o=y(r,"x","slice1d");return S(o.rank===1,()=>"slice1d expects a rank-1 tensor, but got a rank-".concat(o.rank," tensor")),yt(o,[t],[e])}var Yd=N({slice1d_:II});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function kI(r,t,e){let o=y(r,"x","slice2d");return S(o.rank===2,()=>"slice2d expects a rank-2 tensor, but got a rank-".concat(o.rank," tensor")),yt(o,t,e)}var Zd=N({slice2d_:kI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function vI(r,t,e){let o=y(r,"x","slice3d");return S(o.rank===3,()=>"slice3d expects a rank-3 tensor, but got a rank-".concat(o.rank," tensor")),yt(o,t,e)}var Jd=N({slice3d_:vI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function EI(r,t,e){let o=y(r,"x","slice4d");return S(o.rank===4,()=>"slice4d expects a rank-4 tensor, but got a rank-".concat(o.rank," tensor")),yt(o,t,e)}var Qd=N({slice4d_:EI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function AI(r,t=-1){let e=y(r,"logits","softmax","float32");if(t===-1&&(t=e.rank-1),t!==e.rank-1)throw Error("Softmax along a non-last dimension is not yet supported. "+"Logits was rank ".concat(e.rank," and dim was ").concat(t));let o={logits:e},n={dim:t};return T.runKernel(Qa,o,n)}var th=N({softmax_:AI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $I(r){S(r.dtype==="complex64",()=>"The dtype for tf.spectral.fft() must be complex64 "+"but got ".concat(r.dtype,"."));let t={input:r};return T.runKernel("FFT",t)}var Uo=N({fft_:$I});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function CI(r){S(r.dtype==="complex64",()=>"The dtype for tf.spectral.ifft() must be complex64 "+"but got ".concat(r.dtype,"."));let t={input:r};return T.runKernel(xa,t)}var go=N({ifft_:CI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function DI(r){let t=r.shape[r.shape.length-1],e=r.size/t,o;if(t<=2){let n=F(r,[e,t]);o=go(n)}else{let n=[e,2*(t-1)],s=F(Tr(r),[e,t]),a=F(Gr(r),[e,t]),i=Ce(yt(s,[0,1],[e,t-2]),1),p=H(Ce(yt(a,[0,1],[e,t-2]),1),at(-1)),c=At([s,i],1),l=At([a,p],1),u=F(fe(c,l),[n[0],n[1]]);o=go(u)}if(o=Tr(o),r.rank===3&&r.shape[0]!==0){let n=o,s=r.shape[0];o=F(o,[s,o.shape[0]/s,o.shape[1]]),n.dispose()}return o}var lp=N({irfft_:DI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function FI(r,t,e=0){let n={x:y(r,"x","split")},s={numOrSizeSplits:t,axis:e};return T.runKernel(Ja,n,s)}var Sr=N({split_:FI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _I(r,t){S(r.dtype==="float32",()=>"The dtype for rfft() must be real value but got ".concat(r.dtype));let e=r.shape[r.shape.length-1],o=r.size/e,n;if(t!=null&&t<e){let h=r.shape.map(d=>0),x=r.shape.map(d=>d);x[r.shape.length-1]=t,n=yt(r,h,x),e=t}else if(t!=null&&t>e){let h=r.shape.map(x=>x);h[r.shape.length-1]=t-e,n=At([r,sr(h)],r.shape.length-1),e=t}else n=r;let s=Ht(n),a=F(fe(n,s),[o,e]),i=Uo(a),p=Math.floor(e/2)+1,c=Tr(i),l=Gr(i),u=Sr(c,[p,e-p],c.shape.length-1),m=Sr(l,[p,e-p],l.shape.length-1),f=n.shape.slice();return f[n.shape.length-1]=p,F(fe(u[0],m[0]),f)}var Ko=N({rfft_:_I});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function OI(r,t){let e=y(r,"a","squaredDifference"),o=y(t,"b","squaredDifference");[e,o]=lt(e,o),wt(e.shape,o.shape);let n={a:e,b:o},s={};return T.runKernel(Jn,n,s)}var up=N({squaredDifference_:OI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function RI(r,t){let e=y(r,"x","squeeze","string_or_numeric");return F(e,cc(e.shape,t).newShape)}var jo=N({squeeze_:RI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function MI(r,t=0){let e=no(r,"tensors","stack","string_or_numeric");S(e.length>=1,()=>"Pass at least one tensor to tf.stack"),e.length>0&&S(t<=e[0].rank,()=>"Axis must be <= rank of the tensor");let o=e,n={axis:t};return T.runKernel(_a,o,n)}var ce=N({stack_:MI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function PI(r,t=0){let o={x:y(r,"x","step")},n={alpha:t};return T.runKernel(es,o,n)}var mp=N({step_:PI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function BI(r,t,e,o,n=0,s=0,a=0,i=0,p=0){let l={x:y(r,"x","stridedSlice","string_or_numeric")},u={begin:t,end:e,strides:o,beginMask:n,endMask:s,ellipsisMask:a,newAxisMask:i,shrinkAxisMask:p};return T.runKernel(si,l,u)}var rh=N({stridedSlice_:BI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function VI(r){let e={x:y(r,"x","tan","float32")};return T.runKernel("Tan",e)}var oh=N({tan_:VI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Jt(r,t){Ee(r);let e=me(r,t);if(e.length!==1)throw new Error("tensor1d() requires values to be a flat/TypedArray");return ie(r,null,e,t)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Hr(r,t,e){if(Ee(r),t!=null&&t.length!==2)throw new Error("tensor2d() requires shape to have two numbers");let o=me(r,e);if(o.length!==2&&o.length!==1)throw new Error("tensor2d() requires values to be number[][] or flat/TypedArray");if(o.length===1&&t==null)throw new Error("tensor2d() requires shape to be provided when `values` are a flat/TypedArray");return ie(r,t,o,e)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function nh(r,t,e){if(Ee(r),t!=null&&t.length!==3)throw new Error("tensor3d() requires shape to have three numbers");let o=me(r,e);if(o.length!==3&&o.length!==1)throw new Error("tensor3d() requires values to be number[][][] or flat/TypedArray");if(o.length===1&&t==null)throw new Error("tensor3d() requires shape to be provided when `values` are a flat array");return ie(r,t,o,e)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fp(r,t,e){if(Ee(r),t!=null&&t.length!==4)throw new Error("tensor4d() requires shape to have four numbers");let o=me(r,e);if(o.length!==4&&o.length!==1)throw new Error("tensor4d() requires values to be number[][][][] or flat/TypedArray");if(o.length===1&&t==null)throw new Error("tensor4d() requires shape to be provided when `values` are a flat array");return ie(r,t,o,e)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sh(r,t,e){if(Ee(r),t!=null&&t.length!==5)throw new Error("tensor5d() requires shape to have five numbers");let o=me(r,e);if(o.length!==5&&o.length!==1)throw new Error("tensor5d() requires values to be number[][][][][] or flat/TypedArray");if(o.length===1&&t==null)throw new Error("tensor5d() requires shape to be provided when `values` are a flat array");return ie(r,t,o,e)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ah(r,t,e){if(Ee(r),t!=null&&t.length!==6)throw new Error("tensor6d() requires shape to have six numbers");let o=me(r,e);if(o.length!==6&&o.length!==1)throw new Error("tensor6d() requires values to be number[][][][][][] or flat/TypedArray");if(o.length===1&&t==null)throw new Error("tensor6d() requires shape to be provided when `values` are a flat array");return t=t||o,ie(r,t,o,e)}function ih(r,t,e){let o=t.rank>1?t.shape[t.rank-1]:1,n=t.rank>1?t.rank-1:1,s="Must have updates.shape = indices.shape[:batchDim] + "+"shape[sliceDim:], got updates.shape: ".concat(e.shape)+", indices.shape: ".concat(t.shape,", shape: ").concat(r)+", sliceDim: ".concat(o,", and batchDim: ").concat(n,".");if(e.rank<n)throw new Error(s+" update.rank < ".concat(n,". "));if(r.length<o+(e.rank-n))throw new Error(s+" Output shape length < ".concat(o+(e.rank-n)));if(e.rank!==n+r.length-o)throw new Error(s+" update.rank != ".concat(n+r.length-o));for(let a=0;a<n;++a)if(e.shape[a]!==t.shape[a])throw new Error(s+" updates.shape[".concat(a,"] (").concat(e.shape[a],") != indices.shape[").concat(a,"] (").concat(t.shape[a],")."));for(let a=0;a<e.rank-n;++a)if(e.shape[a+n]!==r[a+o])throw new Error(s+" updates.shape[".concat(a+n,"] (").concat(e.shape[a+n],") != shape[").concat(a+n,"] (").concat(r[a+n],")"))}function xs(r,t,e){if(t.rank<1)throw new Error("tf.scatterND() expects the indices to be rank 1 or higher,"+" but the rank was ".concat(t.rank,"."));if(r.rank<1)throw new Error("tf.scatterND() expects the updates to be rank 1 or higher,"+" but the rank was ".concat(r.rank,"."));if(t.dtype!=="int32")throw new Error("The dtype of 'indices' should be int32, but got dtype: ".concat(t.dtype));if(e.length<1)throw new Error("Output rank must be greater or equal to 1, but got shape: ".concat(e));if(e.length===0){if(t.size===0)throw new Error("Indices specified for empty output. indices shape: ".concat(t.shape));if(r.size===0)throw new Error("Updates specified for empty output. updates shape: ".concat(r.shape))}ih(e,t,r)}function zI(r,t,e){let o=t.shape.length,n=o>1?t.shape[o-1]:1,s=e.length,a=1;for(let u=n;u<s;++u)a*=e[u];let i=n<1?1:n,p=ut(t.shape)/i,c=[...Ye(e.slice(0,n)),1],l=ut(e);return{sliceRank:n,numUpdates:p,sliceSize:a,strides:c,outputSize:l}}/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function LI(r,t,e){let o=y(r,"tensor","tensorScatterupdate"),n=y(t,"indices","tensorScatterupdate","int32"),s=y(e,"updates","tensorScatterupdate");if(xs(s,n,o.shape),o.dtype!==s.dtype)throw new Error("tensor and updates must have the same dtype, instead they are ".concat(o.dtype," and ").concat(s.dtype,"."));let a={tensor:o,indices:n,updates:s},i={};return T.runKernel(Ka,a,i)}var ch=N({tensorScatterUpdate_:LI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function GI(r,t=1,e=!0){let o=y(r,"x","topk");if(o.rank===0)throw new Error("topk() expects the input to be of rank 1 or higher");let n=o.shape[o.shape.length-1];if(t<0)throw new Error("'k' passed to topk() must be >= 0 but got ".concat(t));if(t>n)throw new Error("'k' passed to topk() must be <= the last dimension (".concat(n,") ")+"but got ".concat(t));let s={x:o},a={k:t,sorted:e},[i,p]=T.runKernel(ci,s,a);return{values:i,indices:p}}var lh=N({topk_:GI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function WI(r,t=0,e=1,o,n){if(Dt(r),o!=null&&o==="bool")throw new Error("Unsupported data type $ { dtype }");let s=new ho(t,e,o,!0,n),a=et(r,o);for(let i=0;i<a.values.length;i++)a.values[i]=s.nextValue();return a.toTensor()}var uh=N({truncatedNormal_:WI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function qI(r,t=0){let e=y(r,"x","unique","string_or_numeric");S(e.rank>0,()=>"The input tensor must be at least 1D");let o={x:e},n={axis:t},[s,a]=T.runKernel(ui,o,n);return{values:s,indices:a}}var mh=N({unique_:qI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function HI(r,t,e){let o=y(r,"x","unsortedSegmentSum"),n=y(t,"segmentIds","unsortedSegmentSum","int32");S(dr(e),()=>"numSegments must be of dtype int");let s={x:o,segmentIds:n},a={numSegments:e};return T.runKernel(fi,s,a)}var fh=N({unsortedSegmentSum_:HI});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function UI(r,t=0){let e=y(r,"x","unstack","string_or_numeric");S(t>=-e.shape.length&&t<e.shape.length,()=>"Axis = ".concat(t," is not in [-").concat(e.shape.length,", ").concat(e.shape.length,")"));let o={value:e},n={axis:t};return T.runKernel(mi,o,n)}var De=N({unstack_:UI});/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dh(r,t){return ys(r,t,"right")}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hh(r,t=!0,e,o){return T.makeVariable(r,t,e,o)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function dp(r,t){let e=[];for(let s=0;s<t.length;s++)t[s]&&e.push(s);let o=et(r,"int32"),n=et([e.length,r.length],"int32");for(let s=0;s<e.length;s++){let a=o.indexToLoc(e[s]),i=s*r.length;n.values.set(a,i)}return n.toTensor()}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function KI(r){let t=y(r,"condition","whereAsync","bool"),e=await t.data(),o=dp(t.shape,e);return r!==t&&t.dispose(),o}var hp=KI;/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function jI(r,t,e){let o=y(r,"tensor","boolMask"),n=y(t,"mask","boolMask","bool"),s=e??0,a=n.rank,i=o.shape;S(a>0,()=>"mask cannot be scalar"),Pt(i.slice(s,s+a),n.shape,"mask's shape must match the first K dimensions of tensor's shape,");let p=1;for(let x=s;x<s+a;x++)p*=i[x];let c=i.slice(0,s).concat([p],i.slice(s+a)),l=F(o,c),u=F(n,[-1]),m=await hp(u),f=jo(m,[1]),h=Wi(l,f,s);return r!==o&&o.dispose(),t!==n&&n.dispose(),f.dispose(),l.dispose(),u.dispose(),m.dispose(),h}var XI=jI;/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function YI(r,t,e){let o=y(r,"x","transpose");if(t==null&&(t=o.shape.map((a,i)=>i).reverse()),S(o.rank===t.length,()=>"Error in transpose: rank of input ".concat(o.rank," ")+"must match length of perm ".concat(t,".")),t.forEach(a=>{S(a>=0&&a<o.rank,()=>"All entries in 'perm' must be between 0 and ".concat(o.rank-1)+" but got ".concat(t))}),o.rank<=1)return o.clone();let n={x:o},s={perm:t};return o.dtype==="complex64"?ct(()=>{let a=Tr(o),i=Gr(o);return a=T.runKernel(Fo,{x:a},s),i=T.runKernel(Fo,{x:i},s),e&&(i=ee(i)),fe(a,i)}):T.runKernel(Fo,n,s)}var gp=N({transpose_:YI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ZI(r,t,e,o,n=!0){let s=y(r,"v","movingAverage"),a=y(t,"x","movingAverage"),i=y(e,"decay","movingAverage");sm(s,a),S(we(s.shape,a.shape),()=>"Shape mismatch in v and x");let p=at(1),c=st(p,i),l=H(st(a,s),c);if(n){S(o!=null,()=>"When using zeroDebias: true, step is required.");let u=y(o,"step","movingAverage");l=gt(l,st(p,Nr(i,u)))}return Q(s,l)}var JI=N({movingAverage_:ZI});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function QI(r,t,e){Dt(e);let o=y(r,"indices","scatterND","int32"),n=y(t,"updates","scatterND");xs(n,o,e);let s={indices:o,updates:n},a={shape:e};return T.runKernel(Ua,s,a)}var t1=N({scatterND_:QI});function gh(r,t,e,o){if(r.dtype!=="int32")throw new Error("tf.sparseToDense() expects the indices to be int32 type,"+" but the dtype was ".concat(r.dtype,"."));if(r.rank>2)throw new Error("sparseIndices should be a scalar, vector, or matrix,"+" but got shape ".concat(r.shape,"."));let n=r.rank>0?r.shape[0]:1,s=r.rank>1?r.shape[1]:1;if(e.length!==s)throw new Error("outputShape has incorrect number of elements:,"+" ".concat(e.length,", should be: ").concat(s,"."));let a=t.size;if(!(t.rank===0||t.rank===1&&a===n))throw new Error("sparseValues has incorrect shape "+"".concat(t.shape,", should be [] or [").concat(n,"]"));if(t.dtype!==o.dtype)throw new Error("sparseValues.dtype must match defaultValues.dtype")}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function r1(r,t,e,o=0){Dt(e);let n=y(r,"sparseIndices","sparseToDense","int32"),s=y(t,"sparseValues","sparseToDense","string_or_numeric"),a=y(o,"defaultValue","sparseToDense",s.dtype);gh(n,s,e,a);let i={sparseIndices:n,sparseValues:s,defaultValue:a},p={outputShape:e};return T.runKernel(ni,i,p)}var o1=N({sparseToDense_:r1});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function n1(r,t){let e=y(t,"indices","gatherND","int32"),n={params:y(r,"x","gatherND","string_or_numeric"),indices:e};return T.runKernel(ya,n)}var s1=N({gatherND_:n1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yh(r,t){if(t==null)return r.shape.slice();if(we(r.shape,t))return t;if(r.shape.length===t.length){let e=[];for(let o=0;o<r.shape.length;o++)t[o]==null&&r.shape[o]!=null?e.push(r.shape[o]):e.push(t[o]);return e}return t}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function a1(r,t,e,o){let n=y(r,"x","dropout");if(S(n.dtype==="float32",()=>"x has to be a floating point tensor since it's going to be "+"scaled, but got a ".concat(n.dtype," tensor instead.")),S(t>=0&&t<1,()=>"rate must be a float in the range [0, 1), but got ".concat(t,".")),t===0)return r instanceof Bt?n.clone():n;let s=yh(n,e),a=1-t,i=gt(Gi(Q(Ho(s,0,1,"float32",o),a)),a);return H(n,i)}var i1=N({dropout_:a1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hl(r){return Math.floor(Math.pow(2,Math.ceil(Math.log(r)/Math.log(2))))}function bs(r,t,e){let o=1-r%2,n=new Float32Array(r);for(let s=0;s<r;++s){let a=2*Math.PI*s/(r+o-1);n[s]=t-e*Math.cos(a)}return Jt(n,"float32")}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function p1(r,t,e=1){let o=y(r,"predictions","inTopK"),n=y(t,"targets","inTopK");S(o.rank>1,()=>"inTopK() expects the predictions to be of rank 2 or higher, "+"but got ".concat(o.rank)),S(o.rank-1===n.rank,()=>"predictions rank should be 1 larger than targets rank, but got predictions rank "+"".concat(o.rank," and targets rank ").concat(n.rank)),Pt(o.shape.slice(0,o.shape.length-1),n.shape,"predictions's shape should be align with the targets' shape, except the last dimension.");let s=o.shape[o.shape.length-1];S(e>0&&e<=s,()=>"'k' passed to inTopK() must be > 0 && <= the predictions last "+"dimension (".concat(s,"), but got ").concat(e));let a=await o.data(),i=await n.data(),[p,c]=[a.length/s,s],l=lc("bool",p);for(let u=0;u<p;u++){let m=u*c,f=a.subarray(m,m+c),h=[];for(let x=0;x<f.length;x++)h.push({value:f[x],index:x});h.sort((x,d)=>d.value-x.value),l[u]=0;for(let x=0;x<e;x++)if(h[x].index===i[u]){l[u]=1;break}}return r!==o&&o.dispose(),t!==n&&n.dispose(),pe(l,n.shape,"bool")}var c1=p1;var gl={};Et(gl,{conv2d:()=>bh,depthwiseConv2d:()=>Th,matMul:()=>Sh});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function l1(r,t,e,o,n,s="NHWC",a){let i=r;r.rank===3&&(i=F(r,[1,r.shape[0],r.shape[1],r.shape[2]]));let p=t;p.rank===3&&(p=F(t,[1,t.shape[0],t.shape[1],t.shape[2]])),S(i.rank===4,()=>"Error in conv2dDerFilter: input must be rank 4, but got shape "+"".concat(i.shape,".")),S(p.rank===4,()=>"Error in conv2dDerFilter: dy must be rank 4, but got shape "+"".concat(p.shape,".")),S(e.length===4,()=>"Error in conv2dDerFilter: filterShape must be length 4, but got "+"".concat(e,"."));let c=s==="NHWC"?i.shape[3]:i.shape[1],l=s==="NHWC"?p.shape[3]:p.shape[1];S(c===e[2],()=>"Error in conv2dDerFilter: depth of input ".concat(c,") must ")+"match input depth in filter (".concat(e[2],".")),S(l===e[3],()=>"Error in conv2dDerFilter: depth of dy (".concat(l,") must ")+"match output depth for filter (".concat(e[3],").")),Wt("conv2dDerFilter",n,a);let u={x:i,dy:p},m={strides:o,pad:n,dataFormat:s,dimRoundingMode:a,filterShape:e};return T.runKernel(Zs,u,m)}var xh=N({conv2DBackpropFilter_:l1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function yo(r,t,e){if(e==null||e==="linear")return r;if(e==="relu")return H(r,mp(t));throw new Error("Cannot compute gradient for fused activation ".concat(e,"."))}function xo(r,t){let e=t,o=Bi(r.shape,t.shape);return o.length>0&&(e=It(e,o)),F(e,r.shape)}function bo(r,t,e,o){if(t==="linear")return r;if(t==="relu")return qr(r);if(t==="elu")return zi(r);if(t==="relu6")return pp(r);if(t==="prelu")return rp(r,e);if(t==="leakyrelu")return Hi(r,o);if(t==="sigmoid")return rr(r);throw new Error("Unknown fused activation ".concat(t,"."))}var No=(r,t)=>!(r>0)||t==="linear";/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function u1({x:r,filter:t,strides:e,pad:o,dataFormat:n="NHWC",dilations:s=[1,1],dimRoundingMode:a,bias:i,activation:p="linear",preluActivationWeights:c,leakyreluAlpha:l}){if(p=p||"linear",No(T.state.gradientDepth,p)===!1){S(n==="NHWC",()=>"Error in fused conv2d: got dataFormat of ".concat(n," but ")+"only NHWC is currently supported for the case of gradient depth is 0 and the activation is not linear.");let A=Br(r,t,e,o,n,s,a);return i!=null&&(A=Q(A,i)),bo(A,p,c,l)}let u=y(r,"x","conv2d","float32"),m=y(t,"filter","conv2d","float32"),f=u,h=!1;u.rank===3&&(h=!0,f=F(u,[1,u.shape[0],u.shape[1],u.shape[2]])),S(f.rank===4,()=>"Error in fused conv2d: input must be rank 4, but got rank "+"".concat(f.rank,".")),S(m.rank===4,()=>"Error in fused conv2d: filter must be rank 4, but got rank "+"".concat(m.rank,".")),Wt("fused conv2d",o,a);let x=n==="NHWC"?f.shape[3]:f.shape[1];S(m.shape[2]===x,()=>"Error in conv2d: depth of input (".concat(x,") must match ")+"input depth for filter ".concat(m.shape[2],".")),S(se(e,s),()=>"Error in conv2D: Either strides or dilations must be 1. "+"Got strides ".concat(e," and dilations '").concat(s,"'"));let d=io(f.shape,m.shape,e,s,o,a),b;i!=null&&(b=y(i,"bias","fused conv2d"),[b]=lt(b,u),n==="NHWC"?wt(d.outShape,b.shape):(S(b.shape.length<=1,()=>"Error in fused conv2d: only supports scalar or 1-D Tensor bias for NCHW format but got the bias of "+"rank-".concat(b.shape.length,".")),S(b.shape.length===0||b.shape[0]===d.outChannels||b.shape[0]===1,()=>"Error in fused conv2d: bias shape (".concat(b.shape,") is not ")+"compatible with the number of output channels "+"(".concat(d.outChannels,")"))));let k;if(c!=null){let A=c.shape;if(S(A.length<=1||A.length===3,()=>"Error in fused conv2d: only supports scalar, 1-D Tensor or 3-D Tensor PReLU activation weights but got a tensor of "+"rank-".concat(A.length,".")),A.length===1)S(A[0]===1||A[0]===d.outChannels,()=>"Error in fused conv2d: PReLU activation weights "+"(".concat(A,") is not compatible with the number of output ")+"channels (".concat(d.outChannels,")."));else if(A.length===3)try{wt(A,d.outShape)}catch{let D="Error in fused conv2d: PReLU activation weights (".concat(A,") ")+"is not compatible with the output shape of the conv2d "+"(".concat(d.outShape,").");throw Error(D)}k=y(c,"prelu weights","fused conv2d")}let I=(A,$)=>{S(n==="NHWC",()=>"Error in gradient of fused conv2D: got dataFormat of ".concat(n," but only NHWC is currently supported."));let[D,_,O,R]=$,z=yo(A,O,p);S(ao(s),()=>"Error in gradient of fused conv2D: dilation rates greater than 1 "+"are not yet supported in gradients. Got dilations '".concat(s,"'"));let M=Pi(_.shape,z,D,e,o),V=xh(_,z,D.shape,e,o),B=[M,V];if(R!=null){let L=xo(R,z);B.push(L)}return B},v={x:f,filter:m,bias:b,preluActivationWeights:k},E={strides:e,pad:o,dataFormat:n,dilations:s,dimRoundingMode:a,activation:p,leakyreluAlpha:l};return i==null?ge(($,D,_)=>{let O=T.runKernel(os,v,E);return _([D,$,O]),h&&(O=F(O,[O.shape[1],O.shape[2],O.shape[3]])),{value:O,gradFunc:I}})(f,m):ge(($,D,_,O)=>{let R=T.runKernel(os,v,E);return O([D,$,R,_]),h&&(R=F(R,[R.shape[1],R.shape[2],R.shape[3]])),{value:R,gradFunc:I}})(f,m,b)}var bh=N({fusedConv2d_:u1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function m1(r,t,e,o,n,s=[1,1],a){let i=r;r.rank===3&&(i=F(r,[1,r.shape[0],r.shape[1],r.shape[2]]));let p=t;p.rank===3&&(p=F(t,[1,t.shape[0],t.shape[1],t.shape[2]]));let c={x:i,dy:p},l={strides:o,pad:n,dimRoundingMode:a,dilations:s,filterShape:e};return T.runKernel(ia,c,l)}var Nh=N({depthwiseConv2dNativeBackpropFilter_:m1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function f1(r,t,e,o,n,s=[1,1],a){let i=t,p=!1;t.rank===3&&(p=!0,i=F(t,[1,t.shape[0],t.shape[1],t.shape[2]]));let c={dy:i,filter:e},l={strides:o,pad:n,dimRoundingMode:a,dilations:s,inputShape:r},u=T.runKernel(pa,c,l);return p?F(u,[u.shape[1],u.shape[2],u.shape[3]]):u}var wh=N({depthwiseConv2dNativeBackpropInput_:f1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function d1({x:r,filter:t,strides:e,pad:o,dataFormat:n="NHWC",dilations:s=[1,1],dimRoundingMode:a,bias:i,activation:p="linear",preluActivationWeights:c,leakyreluAlpha:l}){if(No(T.state.gradientDepth,p)===!1){let E=Wo(r,t,e,o,n,s,a);return i!=null&&(E=Q(E,i)),bo(E,p,c,l)}let u=y(r,"x","depthwiseConv2d","float32"),m=y(t,"filter","depthwiseConv2d","float32"),f=u,h=!1;u.rank===3&&(h=!0,f=F(u,[1,u.shape[0],u.shape[1],u.shape[2]])),S(f.rank===4,()=>"Error in fused depthwiseConv2d: input must be rank 4, but got "+"rank ".concat(f.rank,".")),S(m.rank===4,()=>"Error in fused depthwiseConv2d: filter must be rank 4, "+"but got rank ".concat(m.rank,".")),S(f.shape[3]===m.shape[2],()=>"Error in fused depthwiseConv2d: number of input channels "+"(".concat(f.shape[3],") must match the inChannels dimension in ")+"filter ".concat(m.shape[2],".")),s==null&&(s=[1,1]),S(se(e,s),()=>"Error in fused depthwiseConv2d: Either strides or dilations must "+"be 1. Got strides ".concat(e," and dilations '").concat(s,"'")),Wt("fused depthwiseConv2d",o,a);let x=io(f.shape,m.shape,e,s,o,a,!0),d;i!=null&&(d=y(i,"bias","fused conv2d"),[d]=lt(d,u),wt(x.outShape,d.shape));let b;c!=null&&(b=y(c,"prelu weights","fused depthwiseConv2d"));let k=(E,A)=>{S(ao(s),()=>"Error in gradient of fused depthwiseConv2d: dilation rates greater than 1 are not yet supported. Got dilations "+"'".concat(s,"'"));let[$,D,_,O]=A,R=yo(E,_,p),z=wh(D.shape,R,$,e,o,s,a),M=Nh(D,R,$.shape,e,o,s,a);if(O!=null){let V=xo(d,R);return[z,M,V]}return[z,M]},I={x:f,filter:m,bias:d,preluActivationWeights:b},v={strides:e,pad:o,dataFormat:n,dilations:s,dimRoundingMode:a,activation:p,leakyreluAlpha:l};return i==null?ge((A,$,D)=>{let _=T.runKernel(ns,I,v);return D([$,A,_]),h&&(_=F(_,[_.shape[1],_.shape[2],_.shape[3]])),{value:_,gradFunc:k}})(f,m):ge((A,$,D,_)=>{let O=T.runKernel(ns,I,v);return _([$,A,O,D]),h&&(O=F(O,[O.shape[1],O.shape[2],O.shape[3]])),{value:O,gradFunc:k}})(f,m,d)}var Th=N({fusedDepthwiseConv2d_:d1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function h1({a:r,b:t,transposeA:e=!1,transposeB:o=!1,bias:n,activation:s="linear",preluActivationWeights:a,leakyreluAlpha:i=.2}){if(No(T.state.gradientDepth,s)===!1){let R=St(r,t,e,o);return n!=null&&(R=Q(R,n)),bo(R,s,a,i)}let p=y(r,"a","fused matMul"),c=y(t,"b","fused matMul");[p,c]=lt(p,c);let l=e?p.shape[p.rank-2]:p.shape[p.rank-1],u=o?c.shape[c.rank-1]:c.shape[c.rank-2],m=e?p.shape[p.rank-1]:p.shape[p.rank-2],f=o?c.shape[c.rank-2]:c.shape[c.rank-1],h=p.shape.slice(0,-2),x=c.shape.slice(0,-2),d=ut(h),b=ut(x);S(l===u,()=>"Error in fused matMul: inner shapes (".concat(l,") and (")+"".concat(u,") of Tensors with shapes ").concat(p.shape," and ")+"".concat(c.shape," and transposeA=").concat(e)+" and transposeB=".concat(o," must match."));let I=wt(p.shape.slice(0,-2),c.shape.slice(0,-2)).concat([m,f]),v=e?F(p,[d,l,m]):F(p,[d,m,l]),E=o?F(c,[b,f,u]):F(c,[b,u,f]),A;n!=null&&(A=y(n,"bias","fused matMul"),[A]=lt(A,p),wt(I,A.shape));let $;a!=null&&($=y(a,"prelu weights","fused matMul"));let D=(R,z)=>{let[M,V,B,L]=z,q=yo(F(R,B.shape),B,s),G,W;if(!e&&!o?(G=St(q,V,!1,!0),W=St(M,q,!0,!1)):!e&&o?(G=St(q,V,!1,!1),W=St(q,M,!0,!1)):e&&!o?(G=St(V,q,!1,!0),W=St(M,q,!1,!1)):(G=St(V,q,!0,!0),W=St(q,M,!0,!0)),n!=null){let U=xo(L,q);return[G,W,U]}else return[G,W]},_={a:v,b:E,bias:A,preluActivationWeights:$},O={transposeA:e,transposeB:o,activation:s,leakyreluAlpha:i};return n==null?ge((z,M,V)=>{let B=T.runKernel(rs,_,O);return V([z,M,B]),{value:F(B,I),gradFunc:D}})(v,E):ge((z,M,V,B)=>{let L=T.runKernel(rs,_,O);return B([z,M,L,V]),{value:F(L,I),gradFunc:D}})(v,E,A)}var Sh=N({fusedMatMul_:h1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 *//**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function g1(r){return bs(r,.54,.46)}var Ih=N({hammingWindow_:g1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function y1(r){return bs(r,.5,.5)}var yp=N({hannWindow_:y1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function x1(r,t,e,o=!1,n=0){let s=0,a=[];for(;s+t<=r.size;)a.push(yt(r,s,t)),s+=e;if(o)for(;s<r.size;){let i=s+t-r.size,p=At([yt(r,s,t-i),or([i],n)]);a.push(p),s+=e}return a.length===0?Hr([],[0,t]):F(At(a),[a.length,t])}var xp=N({frame_:x1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function b1(r,t,e,o,n=yp){o==null&&(o=hl(t));let s=xp(r,t,e),a=H(s,n(t));return Ko(a,o)}var kh=N({stft_:b1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function N1(r,t,e,o,n="bilinear",s=0){let a=y(r,"image","cropAndResize"),i=y(t,"boxes","cropAndResize","float32"),p=y(e,"boxInd","cropAndResize","int32"),c=i.shape[0];S(a.rank===4,()=>"Error in cropAndResize: image must be rank 4,"+"but got rank ".concat(a.rank,".")),S(i.rank===2&&i.shape[1]===4,()=>"Error in cropAndResize: boxes must be have size [".concat(c,",4] ")+"but had shape ".concat(i.shape,".")),S(p.rank===1&&p.shape[0]===c,()=>"Error in cropAndResize: boxInd must be have size [".concat(c,"] ")+"but had shape ".concat(i.shape,".")),S(o.length===2,()=>"Error in cropAndResize: cropSize must be of length 2, but got "+"length ".concat(o.length,".")),S(o[0]>=1&&o[1]>=1,()=>"cropSize must be atleast [1,1], but was ".concat(o)),S(n==="bilinear"||n==="nearest",()=>"method must be bilinear or nearest, but was ".concat(n));let l={image:a,boxes:i,boxInd:p},u={method:n,extrapolationValue:s,cropSize:o};return T.runKernel(oa,l,u)}var vh=N({cropAndResize_:N1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function w1(r){let t=y(r,"image","flipLeftRight","float32");S(t.rank===4,()=>"Error in flipLeftRight: image must be rank 4,"+"but got rank ".concat(t.rank,"."));let e={image:t};return T.runKernel(da,e,{})}var Eh=N({flipLeftRight_:w1});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function T1(r){let t=y(r,"image","grayscaleToRGB"),e=t.rank-1,o=t.shape[e];S(t.rank>=2,()=>"Error in grayscaleToRGB: images must be at least rank 2, "+"but got rank ".concat(t.rank,".")),S(o===1,()=>"Error in grayscaleToRGB: last dimension of a grayscale image "+"should be size 1, but got size ".concat(o,"."));let n=new Array(t.rank);return n.fill(1,0,e),n[e]=3,Lr(t,n)}var Ah=N({grayscaleToRGB_:T1});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function S1(r){let t=y(r,"image","RGBToGrayscale"),e=t.rank-1,o=t.shape[e];S(t.rank>=2,()=>"Error in RGBToGrayscale: images must be at least rank 2, "+"but got rank ".concat(t.rank,".")),S(o===3,()=>"Error in RGBToGrayscale: last dimension of an RGB image "+"should be size 3, but got size ".concat(o,"."));let n=t.dtype,s=Tt(t,"float32"),a=Jt([.2989,.587,.114]),i;switch(t.rank){case 2:i=zr("ij,j->i",s,a);break;case 3:i=zr("ijk,k->ij",s,a);break;case 4:i=zr("ijkl,l->ijk",s,a);break;case 5:i=zr("ijklm,m->ijkl",s,a);break;case 6:i=zr("ijklmn,n->ijklm",s,a);break;default:throw new Error("Not a valid tensor rank.")}return i=Ke(i,-1),Tt(i,n)}var $h=N({rgbToGrayscale_:S1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function I1(r,t,e=0,o=.5){let n=y(r,"image","rotateWithOffset","float32");S(n.rank===4,()=>"Error in rotateWithOffset: image must be rank 4,"+"but got rank ".concat(n.rank,"."));let s={image:n},a={radians:t,fillValue:e,center:o};return T.runKernel(hi,s,a)}var Ch=N({rotateWithOffset_:I1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Pe(r,t,e,o,n,s){o==null&&(o=.5),n==null&&(n=Number.NEGATIVE_INFINITY),s==null&&(s=0);let a=r.shape[0];return e=Math.min(e,a),S(0<=o&&o<=1,()=>"iouThreshold must be in [0, 1], but was '".concat(o,"'")),S(r.rank===2,()=>"boxes must be a 2D tensor, but was of rank '".concat(r.rank,"'")),S(r.shape[1]===4,()=>"boxes must have 4 columns, but 2nd dimension was ".concat(r.shape[1])),S(t.rank===1,()=>"scores must be a 1D tensor"),S(t.shape[0]===a,()=>"scores has incompatible shape with boxes. Expected ".concat(a,", ")+"but was ".concat(t.shape[0])),S(0<=s&&s<=1,()=>"softNmsSigma must be in [0, 1], but was '".concat(s,"'")),{maxOutputSize:e,iouThreshold:o,scoreThreshold:n,softNmsSigma:s}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function k1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY){let s=y(r,"boxes","nonMaxSuppression","float32"),a=y(t,"scores","nonMaxSuppression","float32"),i=Pe(s,a,e,o,n);e=i.maxOutputSize,o=i.iouThreshold,n=i.scoreThreshold;let p={maxOutputSize:e,iouThreshold:o,scoreThreshold:n};return T.runKernel(Aa,{boxes:s,scores:a},p)}var Dh=N({nonMaxSuppression_:k1});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Fh(r,t,e){let o=v1(r,t,e),n=o<0?-(o+1):o;r.splice(n,0,t)}function v1(r,t,e){return A1(r,t,e||E1)}function E1(r,t){return r>t?1:r<t?-1:0}function A1(r,t,e){let o=0,n=r.length,s=0,a=!1;for(;o<n;){s=o+(n-o>>>1);let i=e(t,r[s]);i>0?o=s+1:(n=s,a=!i)}return a?o:-o-1}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function bp(r,t,e,o,n){return yl(r,t,e,o,n,0)}function Np(r,t,e,o,n,s){return yl(r,t,e,o,n,0,!1,s,!0)}function wp(r,t,e,o,n,s){return yl(r,t,e,o,n,s,!0)}function yl(r,t,e,o,n,s,a=!1,i=!1,p=!1){let c=[];for(let d=0;d<t.length;d++)t[d]>n&&c.push({score:t[d],boxIndex:d,suppressBeginIndex:0});c.sort(_h);let l=s>0?-.5/s:0,u=[],m=[];for(;u.length<e&&c.length>0;){let d=c.pop(),{score:b,boxIndex:k,suppressBeginIndex:I}=d;if(b<n)break;let v=!1;for(let E=u.length-1;E>=I;--E){let A=$1(r,k,u[E]);if(A>=o){v=!0;break}if(d.score=d.score*C1(o,l,A),d.score<=n)break}d.suppressBeginIndex=u.length,v||(d.score===b?(u.push(k),m.push(d.score)):d.score>n&&Fh(c,d,_h))}let f=u.length,h=e-f;i&&h>0&&(u.push(...new Array(h).fill(0)),m.push(...new Array(h).fill(0)));let x={selectedIndices:u};return a&&(x.selectedScores=m),p&&(x.validOutputs=f),x}function $1(r,t,e){let o=r.subarray(t*4,t*4+4),n=r.subarray(e*4,e*4+4),s=Math.min(o[0],o[2]),a=Math.min(o[1],o[3]),i=Math.max(o[0],o[2]),p=Math.max(o[1],o[3]),c=Math.min(n[0],n[2]),l=Math.min(n[1],n[3]),u=Math.max(n[0],n[2]),m=Math.max(n[1],n[3]),f=(i-s)*(p-a),h=(u-c)*(m-l);if(f<=0||h<=0)return 0;let x=Math.max(s,c),d=Math.max(a,l),b=Math.min(i,u),k=Math.min(p,m),I=Math.max(b-x,0)*Math.max(k-d,0);return I/(f+h-I)}function C1(r,t,e){let o=Math.exp(t*e*e);return e<=r?o:0}function _h(r,t){return r.score-t.score||r.score===t.score&&t.boxIndex-r.boxIndex}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function D1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY){let s=y(r,"boxes","nonMaxSuppressionAsync"),a=y(t,"scores","nonMaxSuppressionAsync"),i=Pe(s,a,e,o,n);e=i.maxOutputSize,o=i.iouThreshold,n=i.scoreThreshold;let p=await Promise.all([s.data(),a.data()]),c=p[0],l=p[1],{selectedIndices:u}=bp(c,l,e,o,n);return s!==r&&s.dispose(),a!==t&&a.dispose(),Jt(u,"int32")}var Oh=D1;/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function F1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY,s=0){let a=y(r,"boxes","nonMaxSuppression"),i=y(t,"scores","nonMaxSuppression"),p=Pe(a,i,e,o,n,s);e=p.maxOutputSize,o=p.iouThreshold,n=p.scoreThreshold,s=p.softNmsSigma;let c={boxes:a,scores:i},l={maxOutputSize:e,iouThreshold:o,scoreThreshold:n,softNmsSigma:s},u=T.runKernel(Ca,c,l);return{selectedIndices:u[0],selectedScores:u[1]}}var Rh=N({nonMaxSuppressionWithScore_:F1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function _1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY,s=0){let a=y(r,"boxes","nonMaxSuppressionAsync"),i=y(t,"scores","nonMaxSuppressionAsync"),p=Pe(a,i,e,o,n,s);e=p.maxOutputSize,o=p.iouThreshold,n=p.scoreThreshold,s=p.softNmsSigma;let c=await Promise.all([a.data(),i.data()]),l=c[0],u=c[1],{selectedIndices:m,selectedScores:f}=wp(l,u,e,o,n,s);return a!==r&&a.dispose(),i!==t&&i.dispose(),{selectedIndices:Jt(m,"int32"),selectedScores:Jt(f)}}var Mh=_1;/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function O1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY,s=!1){let a=y(r,"boxes","nonMaxSuppression"),i=y(t,"scores","nonMaxSuppression"),p=Pe(a,i,e,o,n,null),c=p.maxOutputSize,l=p.iouThreshold,u=p.scoreThreshold,m={boxes:a,scores:i},f={maxOutputSize:c,iouThreshold:l,scoreThreshold:u,padToMaxOutputSize:s},h=T.runKernel($a,m,f);return{selectedIndices:h[0],validOutputs:h[1]}}var Ph=N({nonMaxSuppressionPadded_:O1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function R1(r,t,e,o=.5,n=Number.NEGATIVE_INFINITY,s=!1){let a=y(r,"boxes","nonMaxSuppressionAsync"),i=y(t,"scores","nonMaxSuppressionAsync"),p=Pe(a,i,e,o,n,null),c=p.maxOutputSize,l=p.iouThreshold,u=p.scoreThreshold,[m,f]=await Promise.all([a.data(),i.data()]),{selectedIndices:h,validOutputs:x}=Np(m,f,c,l,u,s);return a!==r&&a.dispose(),i!==t&&i.dispose(),{selectedIndices:Jt(h,"int32"),validOutputs:at(x,"int32")}}var Bh=R1;/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function M1(r,t,e=!1,o=!1){let n=y(r,"images","resizeBilinear");S(n.rank===3||n.rank===4,()=>"Error in resizeBilinear: x must be rank 3 or 4, but got "+"rank ".concat(n.rank,".")),S(t.length===2,()=>"Error in resizeBilinear: new shape must 2D, but got shape "+"".concat(t,".")),S(o===!1||e===!1,()=>"Error in resizeBilinear: If halfPixelCenters is true, alignCorners must be false.");let s=n,a=!1;n.rank===3&&(a=!0,s=F(n,[1,n.shape[0],n.shape[1],n.shape[2]]));let[]=t,i={images:s},p={alignCorners:e,halfPixelCenters:o,size:t},c=T.runKernel(qa,i,p);return a?F(c,[c.shape[1],c.shape[2],c.shape[3]]):c}var Vh=N({resizeBilinear_:M1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function P1(r,t,e=!1,o=!1){let n=y(r,"images","resizeNearestNeighbor");S(n.rank===3||n.rank===4,()=>"Error in resizeNearestNeighbor: x must be rank 3 or 4, but got "+"rank ".concat(n.rank,".")),S(t.length===2,()=>"Error in resizeNearestNeighbor: new shape must 2D, but got shape "+"".concat(t,".")),S(n.dtype==="float32"||n.dtype==="int32",()=>"`images` must have `int32` or `float32` as dtype"),S(o===!1||e===!1,()=>"Error in resizeNearestNeighbor: If halfPixelCenters is true, alignCorners must be false.");let s=n,a=!1;n.rank===3&&(a=!0,s=F(n,[1,n.shape[0],n.shape[1],n.shape[2]]));let[]=t,i={images:s},p={alignCorners:e,halfPixelCenters:o,size:t},c=T.runKernel(Wa,i,p);return a?F(c,[c.shape[1],c.shape[2],c.shape[3]]):c}var zh=N({resizeNearestNeighbor_:P1});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function B1(r,t="binary",e=!1,o=.5){let n=y(r,"image","threshold"),s=.2989,a=.587,i=.114,p=n.shape[0]*n.shape[1],c=H(Jt([o]),255),l,u,m,f;if(S(n.rank===3,()=>"Error in threshold: image must be rank 3,"+"but got rank ".concat(n.rank,".")),S(n.shape[2]===3||n.shape[2]===1,()=>"Error in threshold: image color channel must be equal to 3 or 1"+"but got ".concat(n.shape[2],".")),S(n.dtype==="int32"||n.dtype==="float32",()=>"Error in dtype: image dtype must be int32 or float32,"+"but got dtype ".concat(n.dtype,".")),S(t==="otsu"||t==="binary",()=>"Method must be binary or otsu, but was ".concat(t)),n.shape[2]===3){[l,u,m]=Sr(n,[1,1,1],-1);let d=H(l,s),b=H(u,a),k=H(m,i);f=Q(Q(d,b),k)}else f=r;if(t==="otsu"){let d=Mi(Tt(cp(f),"int32"),pe([]),256);c=V1(d,p)}let h=e?qo(f,c):co(f,c);return Tt(H(h,255),"int32")}function V1(r,t){let e=Jt([-1]),o=Jt([0]),n=Jt([0]),s,a,i,p,c,l;for(let u=0;u<r.size-1;u++){s=yt(r,0,u+1),a=yt(r,u+1),c=gt(It(s),t),l=gt(It(a),t);let m=It(H(s,Wr(0,s.size)));i=gt(m,It(s));let f=or(a.shape,s.size),h=Q(Wr(0,a.size),f),x=H(a,h);p=gt(It(x),It(a));let d=st(i,p),b=st(i,p),k=H(c,l);n=H(H(k,d),b);let I=co(n,o);o=$e(I,n,o),e=$e(I,Jt([u]),e)}return e}var Lh=N({threshold_:B1});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function z1(r,t,e="nearest",o="constant",n=0,s){let a=y(r,"image","transform","float32"),i=y(t,"transforms","transform","float32");S(a.rank===4,()=>"Error in transform: image must be rank 4,"+"but got rank ".concat(a.rank,".")),S(i.rank===2&&(i.shape[0]===a.shape[0]||i.shape[0]===1)&&i.shape[1]===8,()=>"Error in transform: Input transform should be batch x 8 or 1 x 8"),S(s==null||s.length===2,()=>"Error in transform: outputShape must be [height, width] or null, "+"but got ".concat(s,"."));let p={image:a,transforms:i},c={interpolation:e,fillMode:o,fillValue:n,outputShape:s};return T.runKernel(li,p,c)}var Gh=N({transform_:z1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function L1(r,t,e){let o=y(r,"a","bandPart");S(o.rank>=2,()=>"bandPart(): Rank must be at least 2, got ".concat(o.rank,"."));let n=o.shape,[s,a]=o.shape.slice(-2),i,p;typeof t=="number"?(S(t%1===0,()=>"bandPart(): numLower must be an integer, got ".concat(t,".")),S(t<=s,()=>"bandPart(): numLower (".concat(t,")")+" must not be greater than the number of rows (".concat(s,").")),i=y(t<0?s:t,"numLower","bandPart")):(S(t.dtype==="int32",()=>"bandPart(): numLower's dtype must be an int32."),i=$e(gs(t,0),s,mo(t,s))),typeof e=="number"?(S(e%1===0,()=>"bandPart(): numUpper must be an integer, got ".concat(e,".")),S(e<=a,()=>"bandPart(): numUpper (".concat(e,")")+" must not be greater than the number of columns (".concat(a,").")),p=y(e<0?a:e,"numUpper","bandPart")):(S(e.dtype==="int32",()=>"bandPart(): numUpper's dtype must be an int32."),p=$e(gs(e,0),a,mo(e,a)));let c=F(Wr(0,s,1,"int32"),[-1,1]),l=Wr(0,a,1,"int32"),u=st(c,l),m=lo(qo(u,i),qi(u,ee(p))),f=sr([s,a],o.dtype);return F(ce(De(F(o,[-1,s,a])).map(h=>$e(m,h,f))),n)}var Wh=N({bandPart_:L1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function G1(r){let t;if(Array.isArray(r)){t=!1,S(r!=null&&r.length>0,()=>"Gram-Schmidt process: input must not be null, undefined, or empty");let n=r[0].shape[0];for(let s=1;s<r.length;++s)S(r[s].shape[0]===n,()=>"Gram-Schmidt: Non-unique lengths found in the input vectors: "+"(".concat(r[s].shape[0]," vs. ").concat(n,")"))}else t=!0,r=Sr(r,r.shape[0],0).map(n=>jo(n,[0]));S(r.length<=r[0].shape[0],()=>"Gram-Schmidt: Number of vectors (".concat(r.length,") exceeds ")+"number of dimensions (".concat(r[0].shape[0],")."));let e=[],o=r;for(let n=0;n<r.length;++n)e.push(T.tidy(()=>{let s=o[n];if(n>0)for(let a=0;a<n;++a){let i=H(It(H(e[a],s)),e[a]);s=st(s,i)}return gt(s,po(s,"euclidean"))}));return t?ce(e,0):e}var qh=N({gramSchmidt_:G1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function W1(r,t=!1){if(S(r.rank>=2,()=>"qr() requires input tensor to have a rank >= 2, but got rank ".concat(r.rank)),r.rank===2)return Hh(r,t);{let e=r.shape.slice(0,r.shape.length-2).reduce((p,c)=>p*c),o=De(F(r,[e,r.shape[r.shape.length-2],r.shape[r.shape.length-1]]),0),n=[],s=[];o.forEach(p=>{let[c,l]=Hh(p,t);n.push(c),s.push(l)});let a=F(ce(n,0),r.shape),i=F(ce(s,0),r.shape);return[a,i]}}function Hh(r,t=!1){return T.tidy(()=>{S(r.shape.length===2,()=>"qr2d() requires a 2D Tensor, but got a ".concat(r.shape.length,"D Tensor."));let e=r.shape[0],o=r.shape[1],n=Li(e),s=Ie(r),a=Hr([[1]],[1,1]),i=Ie(a),p=e>=o?o:e;for(let c=0;c<p;++c){let l=s,u=i,m=n;[i,s,n]=T.tidy(()=>{let f=yt(s,[c,c],[e-c,1]),h=po(f),x=yt(s,[c,c],[1,1]),d=$e(co(x,0),Hr([[-1]]),Hr([[1]])),b=st(x,H(d,h)),k=gt(f,b);k.shape[0]===1?i=Ie(a):i=At([a,yt(k,[1,0],[k.shape[0]-1,k.shape[1]])],0);let I=ee(gt(St(d,b),h)),v=yt(s,[c,0],[e-c,o]),E=H(I,i),A=gp(i);if(c===0)s=st(v,St(E,St(A,v)));else{let _=st(v,St(E,St(A,v)));s=At([yt(s,[0,0],[c,o]),_],0)}let $=gp(E),D=yt(n,[0,c],[e,n.shape[1]-c]);if(c===0)n=st(D,St(St(D,i),$));else{let _=st(D,St(St(D,i),$));n=At([yt(n,[0,0],[e,c]),_],1)}return[i,s,n]}),zt([l,u,m])}return!t&&e>o&&(n=yt(n,[0,0],[e,o]),s=yt(s,[0,0],[o,o])),[n,s]})}var Uh=N({qr_:W1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Lt;(function(r){r[r.NONE=0]="NONE",r[r.MEAN=1]="MEAN",r[r.SUM=2]="SUM",r[r.SUM_BY_NONZERO_WEIGHTS=3]="SUM_BY_NONZERO_WEIGHTS"})(Lt||(Lt={}));function q1(r,t,e=Lt.SUM_BY_NONZERO_WEIGHTS){let o=y(r,"losses","computeWeightedLoss"),n=null;t!=null&&(n=y(t,"weights","computeWeightedLoss"));let s=n==null?o:H(o,n);if(e===Lt.NONE)return s;if(e===Lt.SUM)return It(s);if(e===Lt.MEAN){if(n==null)return uo(s);{let a=o.size/n.size,i=gt(It(s),It(n));return a>1?gt(i,at(a)):i}}if(e===Lt.SUM_BY_NONZERO_WEIGHTS){if(n==null)return gt(It(s),at(o.size));{let a=H(n,ar(o.shape)),i=Tt(It(tp(a,at(0))),"float32");return gt(It(s),i)}}throw Error("Unknown reduction: ".concat(e))}var re=N({computeWeightedLoss_:q1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function H1(r,t,e,o=Lt.SUM_BY_NONZERO_WEIGHTS){let n=y(r,"labels","absoluteDifference"),s=y(t,"predictions","absoluteDifference"),a=null;e!=null&&(a=y(e,"weights","absoluteDifference")),Pt(n.shape,s.shape,"Error in absoluteDifference: ");let i=Yt(st(n,s));return re(i,a,o)}var Kh=N({absoluteDifference_:H1});function U1(r,t,e,o,n=Lt.SUM_BY_NONZERO_WEIGHTS){let s=y(r,"labels","cosineDistance"),a=y(t,"predictions","cosineDistance"),i=null;o!=null&&(i=y(o,"weights","cosineDistance")),Pt(s.shape,a.shape,"Error in cosineDistance: ");let p=at(1),c=st(p,It(H(s,a),e,!0));return re(c,i,n)}var jh=N({cosineDistance_:U1});function K1(r,t,e,o=Lt.SUM_BY_NONZERO_WEIGHTS){let n=y(r,"labels","hingeLoss"),s=y(t,"predictions","hingeLoss"),a=null;e!=null&&(a=y(e,"weights","hingeLoss")),Pt(n.shape,s.shape,"Error in hingeLoss: ");let i=at(1);n=st(H(at(2),n),i);let p=qr(st(i,H(n,s)));return re(p,a,o)}var Xh=N({hingeLoss_:K1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function j1(r,t,e,o=1,n=Lt.SUM_BY_NONZERO_WEIGHTS){let s=y(r,"labels","huberLoss"),a=y(t,"predictions","huberLoss"),i=null;e!=null&&(i=y(e,"weights","huberLoss")),Pt(s.shape,a.shape,"Error in huberLoss: ");let p=at(o),c=Yt(st(a,s)),l=mo(c,p),u=st(c,l),m=Q(H(at(.5),Zt(l)),H(p,u));return re(m,i,n)}var Yh=N({huberLoss_:j1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function X1(r,t,e,o=1e-7,n=Lt.SUM_BY_NONZERO_WEIGHTS){let s=y(r,"labels","logLoss"),a=y(t,"predictions","logLoss"),i=null;e!=null&&(i=y(e,"weights","logLoss")),Pt(s.shape,a.shape,"Error in logLoss: ");let p=at(1),c=at(o),l=ee(H(s,wr(Q(a,c)))),u=H(st(p,s),wr(Q(st(p,a),c))),m=st(l,u);return re(m,i,n)}var Zh=N({logLoss_:X1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Y1(r,t,e,o=Lt.SUM_BY_NONZERO_WEIGHTS){let n=y(r,"labels","meanSquaredError"),s=y(t,"predictions","meanSquaredError"),a=null;e!=null&&(a=y(e,"weights","meanSquaredError")),Pt(n.shape,s.shape,"Error in meanSquaredError: ");let i=up(n,s);return re(i,a,o)}var Jh=N({meanSquaredError_:Y1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Z1(r,t){let e=y(r,"labels","sigmoidCrossEntropyWithLogits"),o=y(t,"logits","sigmoidCrossEntropyWithLogits");Pt(e.shape,o.shape,"Error in sigmoidCrossEntropyWithLogits: ");let n=qr(o),s=H(o,e),a=Ui(Me(ee(Yt(o))));return Q(st(n,s),a)}function J1(r,t,e,o=0,n=Lt.SUM_BY_NONZERO_WEIGHTS){let s=y(r,"multiClassLabels","sigmoidCrossEntropy"),a=y(t,"logits","sigmoidCrossEntropy"),i=null;if(e!=null&&(i=y(e,"weights","sigmoidCrossEntropy")),Pt(s.shape,a.shape,"Error in sigmoidCrossEntropy: "),o>0){let c=at(o),l=at(1),u=at(.5);s=Q(H(s,st(l,c)),H(u,c))}let p=Z1(s,a);return re(p,i,n)}var Qh=N({sigmoidCrossEntropy_:J1});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Q1(r,t,e=-1){if(e===-1&&(e=t.rank-1),e!==t.rank-1)throw Error("Softmax cross entropy along a non-last dimension is not yet "+"supported. Labels / logits was rank ".concat(t.rank," ")+"and dim was ".concat(e));return ge((n,s,a)=>{let p=ji(s,[e],!0),c=st(Tt(s,"float32"),p);a([n,c]);let l=ee(H(c,n));return{value:It(l,[e]),gradFunc:(f,h)=>{let[x,d]=h,b=br(f.shape,[e]);return[H(F(f,b),st(Tt(x,"float32"),Me(d))),H(F(f,b),st(Me(d),Tt(x,"float32")))]}}})(r,t)}function tk(r,t,e,o=0,n=Lt.SUM_BY_NONZERO_WEIGHTS){let s=y(r,"onehotLabels","softmaxCrossEntropy"),a=y(t,"logits","softmaxCrossEntropy"),i=null;if(e!=null&&(i=y(e,"weights","softmaxCrossEntropy")),Pt(s.shape,a.shape,"Error in softmaxCrossEntropy: "),o>0){let c=at(o),l=at(1),u=at(s.shape[1]);s=Q(H(s,st(l,c)),gt(c,u))}let p=Q1(s,a);return re(p,i,n)}var tg=N({softmaxCrossEntropy_:tk});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ek(r,t,e,o){let n=y(r,"indices","sparseFillEmptyRows","int32"),s=y(t,"values","sparseFillEmptyRows"),a=y(e,"denseShape","sparseFillEmptyRows","int32"),i=y(o,"defaultValue","sparseFillEmptyRows",s.dtype);if(n.rank!==2)throw new Error("Indices should be Tensor2D but received shape\n        ".concat(n.shape));if(s.rank!==1)throw new Error("Values should be Tensor1D but received shape ".concat(s.shape));if(a.rank!==1)throw new Error("Dense shape should be Tensor1D but received shape ".concat(a.shape));if(i.rank!==0)throw new Error("Default value should be a scalar but received shape ".concat(i.shape));let p={indices:n,values:s,denseShape:a,defaultValue:i},c=T.runKernel(ti,p);return{outputIndices:c[0],outputValues:c[1],emptyRowIndicator:c[2],reverseIndexMap:c[3]}}var eg=N({sparseFillEmptyRows_:ek});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function rk(r,t,e){let o=y(r,"inputIndices","sparseReshape","int32"),n=y(t,"inputShape","sparseReshape","int32"),s=y(e,"newShape","sparseReshape","int32");if(o.rank!==2)throw new Error("Input indices should be Tensor2D but received shape\n        ".concat(o.shape));if(n.rank!==1)throw new Error("Input shape should be Tensor1D but received shape ".concat(n.shape));if(s.rank!==1)throw new Error("New shape should be Tensor1D but received shape ".concat(s.shape));let a={inputIndices:o,inputShape:n,newShape:s},i=T.runKernel(ei,a);return{outputIndices:i[0],outputShape:i[1]}}var rg=N({sparseReshape_:rk});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ok(r,t,e){let o=y(r,"data","sparseSegmentMean"),n=y(t,"indices","sparseSegmentMean","int32"),s=y(e,"segmentIds","sparseSegmentMean","int32");if(o.rank<1)throw new Error("Data should be at least 1 dimensional but received scalar");if(n.rank!==1)throw new Error("Indices should be Tensor1D but received shape\n          ".concat(n.shape));if(s.rank!==1)throw new Error("Segment ids should be Tensor1D but received shape\n          ".concat(s.shape));let a={data:o,indices:n,segmentIds:s};return T.runKernel(ri,a)}var og=N({sparseSegmentMean_:ok});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function nk(r,t,e){let o=y(r,"data","sparseSegmentSum"),n=y(t,"indices","sparseSegmentSum","int32"),s=y(e,"segmentIds","sparseSegmentSum","int32");if(o.rank<1)throw new Error("Data should be at least 1 dimensional but received scalar");if(n.rank!==1)throw new Error("Indices should be Tensor1D but received shape\n         ".concat(n.shape));if(s.rank!==1)throw new Error("Segment ids should be Tensor1D but received shape\n         ".concat(s.shape));let a={data:o,indices:n,segmentIds:s};return T.runKernel(oi,a)}var ng=N({sparseSegmentSum_:nk});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sk(r,t,e,o,n,s,a,i){let p=y(r,"data","stringNGrams","string");if(p.dtype!=="string")throw new Error("Data must be of datatype string");if(p.shape.length!==1)throw new Error("Data must be a vector, saw: ".concat(p.shape));let c=y(t,"dataSplits","stringNGrams");if(c.dtype!=="int32")throw new Error("Data splits must be of datatype int32");let l={separator:e,nGramWidths:o,leftPad:n,rightPad:s,padWidth:a,preserveShortSequences:i},u={data:p,dataSplits:c},m=T.runKernel(ai,u,l);return{nGrams:m[0],nGramsSplits:m[1]}}var sg=N({stringNGrams_:sk});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ak(r,t,e=!0){let o=y(r,"input","stringSplit","string"),n=y(t,"delimiter","stringSplit","string");if(o.rank!==1)throw new Error("Input should be Tensor1D but received shape ".concat(o.shape));if(n.rank!==0)throw new Error("Delimiter should be a scalar but received shape ".concat(n.shape));let s={skipEmpty:e},a={input:o,delimiter:n},i=T.runKernel(ii,a,s);return{indices:i[0],values:i[1],shape:i[2]}}var ag=N({stringSplit_:ak});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ik(r,t){let e=y(r,"input","stringToHashBucketFast","string"),o={numBuckets:t};if(t<=0)throw new Error("Number of buckets must be at least 1");let n={input:e};return T.runKernel(pi,n,o)}var ig=N({stringToHashBucketFast_:ik});/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function pk(r,t,e,o=!0){let n=y(r,"input","staticRegexReplace","string"),s={pattern:t,rewrite:e,replaceGlobal:o};return T.runKernel(Qn,{x:n},s)}var pg=N({staticRegexReplace_:pk});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ck={fft:Uo,ifft:go,rfft:Ko,irfft:lp},lk={hammingWindow:Ih,hannWindow:yp,frame:xp,stft:kh},uk={flipLeftRight:Eh,grayscaleToRGB:Ah,resizeNearestNeighbor:zh,resizeBilinear:Vh,rgbToGrayscale:$h,rotateWithOffset:Ch,cropAndResize:vh,nonMaxSuppression:Dh,nonMaxSuppressionAsync:Oh,nonMaxSuppressionWithScore:Rh,nonMaxSuppressionWithScoreAsync:Mh,nonMaxSuppressionPadded:Ph,nonMaxSuppressionPaddedAsync:Bh,threshold:Lh,transform:Gh},mk={bandPart:Wh,gramSchmidt:qh,qr:Uh},fk={absoluteDifference:Kh,computeWeightedLoss:re,cosineDistance:jh,hingeLoss:Xh,huberLoss:Yh,logLoss:Zh,meanSquaredError:Jh,sigmoidCrossEntropy:Qh,softmaxCrossEntropy:tg},dk={sparseFillEmptyRows:eg,sparseReshape:rg,sparseSegmentMean:og,sparseSegmentSum:ng},hk={stringNGrams:sg,stringSplit:ag,stringToHashBucketFast:ig,staticRegexReplace:pg};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var gk=new Map,yk=new Map,Tp=class{getClassName(){return this.constructor.className}static fromConfig(t,e){return new t(e)}},xl=class r{constructor(){this.classNameMap={}}static getMap(){return r.instance==null&&(r.instance=new r),r.instance}static register(t){r.getMap().classNameMap[t.className]=[t,t.fromConfig]}};function cg(r,t,e){S(r.className!=null,()=>"Class being registered does not have the static className property defined."),S(typeof r.className=="string",()=>"className is required to be a string, but got type "+typeof r.className),S(r.className.length>0,()=>"Class being registered has an empty-string as its className, which is disallowed."),typeof t>"u"&&(t="Custom"),typeof e>"u"&&(e=r.className);let o=e,n=t+">"+o;return xl.register(r),gk.set(n,r),yk.set(r,n),r}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ye=class extends Tp{minimize(t,e=!1,o){let{value:n,grads:s}=this.computeGradients(t,o);if(o!=null){let a=o.map(i=>({name:i.name,tensor:s[i.name]}));this.applyGradients(a)}else this.applyGradients(s);return zt(s),e?n:(n.dispose(),null)}get iterations(){return this.iterations_==null&&(this.iterations_=0),this.iterations_}incrementIterations(){this.iterations_=this.iterations+1}computeGradients(t,e){return Uf(t,e)}dispose(){this.iterations_!=null&&zt(this.iterations_)}async saveIterations(){return this.iterations_==null&&(this.iterations_=0),{name:"iter",tensor:at(this.iterations_,"int32")}}async getWeights(){throw new Error("getWeights() is not implemented for this optimizer yet.")}async setWeights(t){throw new Error("setWeights() is not implemented for this optimizer class "+"".concat(this.getClassName()))}async extractIterations(t){return this.iterations_=(await t[0].tensor.data())[0],t.slice(1)}};Object.defineProperty(ye,Symbol.hasInstance,{value:r=>r.minimize!=null&&r.computeGradients!=null&&r.applyGradients!=null});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Sp=class extends ye{static get className(){return"Adadelta"}constructor(t,e,o=null){super(),this.learningRate=t,this.rho=e,this.epsilon=o,this.accumulatedGrads=[],this.accumulatedUpdates=[],o==null&&(this.epsilon=T.backend.epsilon())}applyGradients(t){(Array.isArray(t)?t.map(o=>o.name):Object.keys(t)).forEach((o,n)=>{let s=T.registeredVariables[o],a=!1;this.accumulatedGrads[n]==null&&(this.accumulatedGrads[n]={originalName:"".concat(o,"/accum_grad"),variable:ct(()=>Ht(s).variable(a))}),this.accumulatedUpdates[n]==null&&(this.accumulatedUpdates[n]={originalName:"".concat(o,"/accum_var"),variable:ct(()=>Ht(s).variable(a))});let i=Array.isArray(t)?t[n].tensor:t[o];if(i==null)return;let p=this.accumulatedGrads[n].variable,c=this.accumulatedUpdates[n].variable;ct(()=>{let l=Q(H(p,this.rho),H(Zt(i),1-this.rho)),u=H(gt(he(Q(c,this.epsilon)),he(Q(p,this.epsilon))),i),m=Q(H(c,this.rho),H(Zt(u),1-this.rho));p.assign(l),c.assign(m);let f=Q(H(u,-this.learningRate),s);s.assign(f)})}),this.incrementIterations()}dispose(){this.accumulatedUpdates!=null&&(zt(this.accumulatedGrads.map(t=>t.variable)),zt(this.accumulatedUpdates.map(t=>t.variable)))}async getWeights(){let t=[...this.accumulatedGrads,...this.accumulatedUpdates];return[await this.saveIterations()].concat(t.map(e=>({name:e.originalName,tensor:e.variable})))}async setWeights(t){t=await this.extractIterations(t);let e=t.length/2,o=!1;this.accumulatedGrads=t.slice(0,e).map(n=>({originalName:n.name,variable:n.tensor.variable(o)})),this.accumulatedUpdates=t.slice(e,e*2).map(n=>({originalName:n.name,variable:n.tensor.variable(o)}))}getConfig(){return{learningRate:this.learningRate,rho:this.rho,epsilon:this.epsilon}}static fromConfig(t,e){return new t(e.learningRate,e.rho,e.epsilon)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ip=class extends ye{static get className(){return"Adagrad"}constructor(t,e=.1){super(),this.learningRate=t,this.initialAccumulatorValue=e,this.accumulatedGrads=[]}applyGradients(t){(Array.isArray(t)?t.map(o=>o.name):Object.keys(t)).forEach((o,n)=>{let s=T.registeredVariables[o];this.accumulatedGrads[n]==null&&(this.accumulatedGrads[n]={originalName:"".concat(o,"/accumulator"),variable:ct(()=>or(s.shape,this.initialAccumulatorValue).variable(!1))});let a=Array.isArray(t)?t[n].tensor:t[o];if(a==null)return;let i=this.accumulatedGrads[n].variable;ct(()=>{let p=Q(i,Zt(a));i.assign(p);let c=Q(H(gt(a,he(Q(p,T.backend.epsilon()))),-this.learningRate),s);s.assign(c)})}),this.incrementIterations()}dispose(){this.accumulatedGrads!=null&&zt(this.accumulatedGrads.map(t=>t.variable))}async getWeights(){return[await this.saveIterations()].concat(this.accumulatedGrads.map(t=>({name:t.originalName,tensor:t.variable})))}async setWeights(t){t=await this.extractIterations(t);let e=!1;this.accumulatedGrads=t.map(o=>({originalName:o.name,variable:o.tensor.variable(e)}))}getConfig(){return{learningRate:this.learningRate,initialAccumulatorValue:this.initialAccumulatorValue}}static fromConfig(t,e){return new t(e.learningRate,e.initialAccumulatorValue)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var kp=class extends ye{static get className(){return"Adam"}constructor(t,e,o,n=null){super(),this.learningRate=t,this.beta1=e,this.beta2=o,this.epsilon=n,this.accumulatedFirstMoment=[],this.accumulatedSecondMoment=[],ct(()=>{this.accBeta1=at(e).variable(),this.accBeta2=at(o).variable()}),n==null&&(this.epsilon=T.backend.epsilon())}applyGradients(t){let e=Array.isArray(t)?t.map(o=>o.name):Object.keys(t);ct(()=>{let o=st(1,this.accBeta1),n=st(1,this.accBeta2);e.forEach((s,a)=>{let i=T.registeredVariables[s],p=!1;this.accumulatedFirstMoment[a]==null&&(this.accumulatedFirstMoment[a]={originalName:"".concat(s,"/m"),variable:ct(()=>Ht(i).variable(p))}),this.accumulatedSecondMoment[a]==null&&(this.accumulatedSecondMoment[a]={originalName:"".concat(s,"/v"),variable:ct(()=>Ht(i).variable(p))});let c=Array.isArray(t)?t[a].tensor:t[s];if(c==null)return;let l=this.accumulatedFirstMoment[a].variable,u=this.accumulatedSecondMoment[a].variable,m=Q(H(l,this.beta1),H(c,1-this.beta1)),f=Q(H(u,this.beta2),H(Zt(c),1-this.beta2)),h=gt(m,o),x=gt(f,n);l.assign(m),u.assign(f);let d=Q(H(gt(h,Q(he(x),this.epsilon)),-this.learningRate),i);i.assign(d)}),this.accBeta1.assign(H(this.accBeta1,this.beta1)),this.accBeta2.assign(H(this.accBeta2,this.beta2))}),this.incrementIterations()}dispose(){this.accBeta1.dispose(),this.accBeta2.dispose(),this.accumulatedFirstMoment!=null&&zt(this.accumulatedFirstMoment.map(t=>t.variable)),this.accumulatedSecondMoment!=null&&zt(this.accumulatedSecondMoment.map(t=>t.variable))}async getWeights(){let t=[...this.accumulatedFirstMoment,...this.accumulatedSecondMoment];return[await this.saveIterations()].concat(t.map(e=>({name:e.originalName,tensor:e.variable})))}async setWeights(t){t=await this.extractIterations(t),ct(()=>{this.accBeta1.assign(Nr(this.beta1,this.iterations_+1)),this.accBeta2.assign(Nr(this.beta2,this.iterations_+1))});let e=t.length/2,o=!1;this.accumulatedFirstMoment=t.slice(0,e).map(n=>({originalName:n.name,variable:n.tensor.variable(o)})),this.accumulatedSecondMoment=t.slice(e,e*2).map(n=>({originalName:n.name,variable:n.tensor.variable(o)}))}getConfig(){return{learningRate:this.learningRate,beta1:this.beta1,beta2:this.beta2,epsilon:this.epsilon}}static fromConfig(t,e){return new t(e.learningRate,e.beta1,e.beta2,e.epsilon)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var vp=class extends ye{static get className(){return"Adamax"}constructor(t,e,o,n=null,s=0){super(),this.learningRate=t,this.beta1=e,this.beta2=o,this.epsilon=n,this.decay=s,this.accumulatedFirstMoment=[],this.accumulatedWeightedInfNorm=[],ct(()=>{this.iteration=at(0).variable(),this.accBeta1=at(e).variable()}),n==null&&(this.epsilon=T.backend.epsilon())}applyGradients(t){let e=Array.isArray(t)?t.map(o=>o.name):Object.keys(t);ct(()=>{let o=st(1,this.accBeta1),n=gt(-this.learningRate,Q(H(this.iteration,this.decay),1));e.forEach((s,a)=>{let i=T.registeredVariables[s],p=!1;this.accumulatedFirstMoment[a]==null&&(this.accumulatedFirstMoment[a]={originalName:"".concat(s,"/m"),variable:Ht(i).variable(p)}),this.accumulatedWeightedInfNorm[a]==null&&(this.accumulatedWeightedInfNorm[a]={originalName:"".concat(s,"/v"),variable:Ht(i).variable(p)});let c=Array.isArray(t)?t[a].tensor:t[s];if(c==null)return;let l=this.accumulatedFirstMoment[a].variable,u=this.accumulatedWeightedInfNorm[a].variable,m=Q(H(l,this.beta1),H(c,1-this.beta1)),f=H(u,this.beta2),h=Yt(c),x=Qi(f,h);l.assign(m),u.assign(x);let d=Q(H(gt(n,o),gt(m,Q(x,this.epsilon))),i);i.assign(d)}),this.iteration.assign(Q(this.iteration,1)),this.accBeta1.assign(H(this.accBeta1,this.beta1))}),this.incrementIterations()}dispose(){this.accBeta1.dispose(),this.iteration.dispose(),this.accumulatedFirstMoment!=null&&zt(this.accumulatedFirstMoment.map(t=>t.variable)),this.accumulatedWeightedInfNorm!=null&&zt(this.accumulatedWeightedInfNorm.map(t=>t.variable))}async getWeights(){throw new Error("getWeights() is not implemented for Adamax yet.")}async setWeights(t){throw new Error("setWeights() is not implemented for Adamax yet.")}getConfig(){return{learningRate:this.learningRate,beta1:this.beta1,beta2:this.beta2,epsilon:this.epsilon,decay:this.decay}}static fromConfig(t,e){return new t(e.learningRate,e.beta1,e.beta2,e.epsilon,e.decay)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Xo=class extends ye{static get className(){return"SGD"}constructor(t){super(),this.learningRate=t,this.setLearningRate(t)}applyGradients(t){(Array.isArray(t)?t.map(o=>o.name):Object.keys(t)).forEach((o,n)=>{let s=Array.isArray(t)?t[n].tensor:t[o];if(s==null)return;let a=T.registeredVariables[o];ct(()=>{let i=Q(H(this.c,s),a);a.assign(i)})}),this.incrementIterations()}setLearningRate(t){this.learningRate=t,this.c!=null&&this.c.dispose(),this.c=de(at(-t))}dispose(){this.c.dispose()}async getWeights(){return[await this.saveIterations()]}async setWeights(t){if(t=await this.extractIterations(t),t.length!==0)throw new Error("SGD optimizer does not have settable weights.")}getConfig(){return{learningRate:this.learningRate}}static fromConfig(t,e){return new t(e.learningRate)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ep=class extends Xo{static get className(){return"Momentum"}constructor(t,e,o=!1){super(t),this.learningRate=t,this.momentum=e,this.useNesterov=o,this.accumulations=[],this.m=at(this.momentum)}applyGradients(t){(Array.isArray(t)?t.map(o=>o.name):Object.keys(t)).forEach((o,n)=>{let s=T.registeredVariables[o];this.accumulations[n]==null&&(this.accumulations[n]={originalName:"".concat(o,"/momentum"),variable:ct(()=>Ht(s).variable(!1))});let a=this.accumulations[n].variable,i=Array.isArray(t)?t[n].tensor:t[o];i!=null&&ct(()=>{let p,c=Q(H(this.m,a),i);this.useNesterov?p=Q(H(this.c,Q(i,H(c,this.m))),s):p=Q(H(this.c,c),s),a.assign(c),s.assign(p)})}),this.incrementIterations()}dispose(){this.m.dispose(),this.accumulations!=null&&zt(this.accumulations.map(t=>t.variable))}setMomentum(t){this.momentum=t}async getWeights(){return[await this.saveIterations()].concat(this.accumulations.map(t=>({name:t.originalName,tensor:t.variable})))}async setWeights(t){t=await this.extractIterations(t);let e=!1;this.accumulations=t.map(o=>({originalName:o.name,variable:o.tensor.variable(e)}))}getConfig(){return{learningRate:this.learningRate,momentum:this.momentum,useNesterov:this.useNesterov}}static fromConfig(t,e){return new t(e.learningRate,e.momentum,e.useNesterov)}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ap=class extends ye{static get className(){return"RMSProp"}constructor(t,e=.9,o=0,n=null,s=!1){if(super(),this.learningRate=t,this.decay=e,this.momentum=o,this.epsilon=n,this.accumulatedMeanSquares=[],this.accumulatedMoments=[],this.accumulatedMeanGrads=[],this.centered=s,n==null&&(this.epsilon=T.backend.epsilon()),t==null)throw new Error("learningRate for RMSPropOptimizer must be defined.")}applyGradients(t){(Array.isArray(t)?t.map(o=>o.name):Object.keys(t)).forEach((o,n)=>{let s=T.registeredVariables[o],a=!1;this.accumulatedMeanSquares[n]==null&&(this.accumulatedMeanSquares[n]={originalName:"".concat(o,"/rms"),variable:ct(()=>Ht(s).variable(a))}),this.accumulatedMoments[n]==null&&(this.accumulatedMoments[n]={originalName:"".concat(o,"/momentum"),variable:ct(()=>Ht(s).variable(a))}),this.accumulatedMeanGrads[n]==null&&this.centered&&(this.accumulatedMeanGrads[n]={originalName:"".concat(o,"/mg"),variable:ct(()=>Ht(s).variable(a))});let i=Array.isArray(t)?t[n].tensor:t[o];if(i==null)return;let p=this.accumulatedMeanSquares[n].variable,c=this.accumulatedMoments[n].variable;ct(()=>{let l=Q(H(p,this.decay),H(Zt(i),1-this.decay));if(this.centered){let u=this.accumulatedMeanGrads[n].variable,m=Q(H(u,this.decay),H(i,1-this.decay)),f=gt(H(i,this.learningRate),he(st(l,Q(Zt(m),this.epsilon)))),h=Q(H(c,this.momentum),f);p.assign(l),u.assign(m),c.assign(h);let x=st(s,h);s.assign(x)}else{let u=Q(H(p,this.decay),H(Zt(i),1-this.decay)),m=Q(H(c,this.momentum),gt(H(i,this.learningRate),he(Q(u,this.epsilon))));p.assign(u),c.assign(m);let f=st(s,m);s.assign(f)}})}),this.incrementIterations()}dispose(){this.accumulatedMeanSquares!=null&&zt(this.accumulatedMeanSquares.map(t=>t.variable)),this.accumulatedMeanGrads!=null&&this.centered&&zt(this.accumulatedMeanGrads.map(t=>t.variable)),this.accumulatedMoments!=null&&zt(this.accumulatedMoments.map(t=>t.variable))}async getWeights(){let t=[...this.accumulatedMeanSquares,...this.accumulatedMoments];return this.centered&&t.push(...this.accumulatedMeanGrads),[await this.saveIterations()].concat(t.map(e=>({name:e.originalName,tensor:e.variable})))}async setWeights(t){t=await this.extractIterations(t);let e=this.centered?t.length/3:t.length/2,o=!1;this.accumulatedMeanSquares=t.slice(0,e).map(n=>({originalName:n.name,variable:n.tensor.variable(o)})),this.accumulatedMoments=t.slice(e,e*2).map(n=>({originalName:n.name,variable:n.tensor.variable(o)})),this.centered&&(this.accumulatedMeanGrads=t.slice(e*2,e*3).map(n=>({originalName:n.name,variable:n.tensor.variable(o)})))}getConfig(){return{learningRate:this.learningRate,decay:this.decay,momentum:this.momentum,epsilon:this.epsilon,centered:this.centered}}static fromConfig(t,e){return new t(e.learningRate,e.decay,e.momentum,e.epsilon,e.centered)}};/**
 * @license
 * Copyright 2022 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var xk=[Sp,Ip,kp,vp,Ep,Ap,Xo];function lg(){for(let r of xk)cg(r)}var Ts={};Et(Ts,{CompositeArrayBuffer:()=>te,browserFiles:()=>mg,browserHTTPRequest:()=>gg,concatenateArrayBuffers:()=>Nm,copyModel:()=>Om,decodeWeights:()=>vi,decodeWeightsStream:()=>Ei,encodeWeights:()=>gm,fromMemory:()=>yg,fromMemorySync:()=>Il,getLoadHandlers:()=>Im,getModelArtifactsForJSON:()=>Vo,getModelArtifactsForJSONSync:()=>zc,getModelArtifactsInfoForJSON:()=>Ze,getSaveHandlers:()=>Sm,getWeightSpecs:()=>us,http:()=>Cp,isHTTPScheme:()=>$p,listModels:()=>Fm,loadWeights:()=>dg,moveModel:()=>Rm,registerLoadRouter:()=>Tm,registerSaveRouter:()=>wm,removeModel:()=>_m,weightsLoaderFactory:()=>Tl,withSaveHandler:()=>xg,withSaveHandlerSync:()=>bg});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var bk="model",Nk=".json",wk=".weights.bin";function ug(r){return new Promise(t=>setTimeout(t)).then(r)}var Yo=class r{constructor(t){if(!rt().getBool("IS_BROWSER"))throw new Error("browserDownloads() cannot proceed because the current environment is not a browser.");t.startsWith(r.URL_SCHEME)&&(t=t.slice(r.URL_SCHEME.length)),(t==null||t.length===0)&&(t=bk),this.modelJsonFileName=t+Nk,this.weightDataFileName=t+wk}async save(t){if(typeof document>"u")throw new Error("Browser downloads are not supported in this environment since `document` is not present");let e=te.join(t.weightData),o=window.URL.createObjectURL(new Blob([e],{type:"application/octet-stream"}));if(t.modelTopology instanceof ArrayBuffer)throw new Error("BrowserDownloads.save() does not support saving model topology in binary formats yet.");{let n=[{paths:["./"+this.weightDataFileName],weights:t.weightSpecs}],s=Ai(t,n),a=window.URL.createObjectURL(new Blob([JSON.stringify(s)],{type:"application/json"})),i=this.modelJsonAnchor==null?document.createElement("a"):this.modelJsonAnchor;if(i.download=this.modelJsonFileName,i.href=a,await ug(()=>i.dispatchEvent(new MouseEvent("click"))),t.weightData!=null){let p=this.weightDataAnchor==null?document.createElement("a"):this.weightDataAnchor;p.download=this.weightDataFileName,p.href=o,await ug(()=>p.dispatchEvent(new MouseEvent("click")))}return{modelArtifactsInfo:Ze(t)}}}};Yo.URL_SCHEME="downloads://";var bl=class{constructor(t){if(t==null||t.length<1)throw new Error("When calling browserFiles, at least 1 file is required, "+"but received ".concat(t));this.jsonFile=t[0],this.weightsFiles=t.slice(1)}async load(){return new Promise((t,e)=>{let o=new FileReader;o.onload=n=>{let s=JSON.parse(n.target.result),a=s.modelTopology;if(a==null){e(new Error("modelTopology field is missing from file ".concat(this.jsonFile.name)));return}if(s.weightsManifest==null){e(new Error("weightManifest field is missing from file ".concat(this.jsonFile.name)));return}if(this.weightsFiles.length===0){t({modelTopology:a});return}let p=Vo(s,c=>this.loadWeights(c));t(p)},o.onerror=n=>e("Failed to read model topology and weights manifest JSON "+"from file '".concat(this.jsonFile.name,"'. BrowserFiles supports loading ")+"Keras-style tf.Model artifacts only."),o.readAsText(this.jsonFile)})}loadWeights(t){let e=[],o=[];for(let a of t)e.push(...a.weights),o.push(...a.paths);let n=this.checkManifestAndWeightFiles(t),s=o.map(a=>this.loadWeightsFile(a,n[a]));return Promise.all(s).then(a=>[e,a])}loadWeightsFile(t,e){return new Promise((o,n)=>{let s=new FileReader;s.onload=a=>{let i=a.target.result;o(i)},s.onerror=a=>n("Failed to weights data from file of path '".concat(t,"'.")),s.readAsArrayBuffer(e)})}checkManifestAndWeightFiles(t){let e=[],o=this.weightsFiles.map(s=>Vc(s.name)),n={};for(let s of t)s.paths.forEach(a=>{let i=Vc(a);if(e.indexOf(i)!==-1)throw new Error("Duplicate file basename found in weights manifest: "+"'".concat(i,"'"));if(e.push(i),o.indexOf(i)===-1)throw new Error("Weight file with basename '".concat(i,"' is not provided."));n[a]=this.weightsFiles[o.indexOf(i)]});if(e.length!==this.weightsFiles.length)throw new Error("Mismatch in the number of files in weights manifest "+"(".concat(e.length,") and the number of weight files provided ")+"(".concat(this.weightsFiles.length,")."));return n}},Tk=r=>rt().getBool("IS_BROWSER")&&!Array.isArray(r)&&r.startsWith(Yo.URL_SCHEME)?Sk(r.slice(Yo.URL_SCHEME.length)):null;Kt.registerSaveRouter(Tk);function Sk(r="model"){return new Yo(r)}function mg(r){return new bl(r)}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Nl(r,t,e,o){a(r),e=e??0,o=o??1,i(e,o);let n=0,s=p=>(p.then(c=>{let l=e+ ++n/r.length*(o-e);return t(l),c}),p);function a(p){S(p!=null&&Array.isArray(p)&&p.length>0,()=>"promises must be a none empty array")}function i(p,c){S(p>=0&&p<=1,()=>"Progress fraction must be in range [0, 1], but "+"got startFraction ".concat(p)),S(c>=0&&c<=1,()=>"Progress fraction must be in range [0, 1], but "+"got endFraction ".concat(c)),S(c>=p,()=>"startFraction must be no more than endFraction, but "+"got startFraction ".concat(p," and endFraction ")+"".concat(c))}return Promise.all(r.map(s))}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function wl(r,t){t==null&&(t={});let e=t.fetchFunc==null?rt().platform.fetch:t.fetchFunc,o=r.map(u=>e(u,t.requestInit,{isBinary:!0})),i=(t.onProgress==null?await Promise.all(o):await Nl(o,t.onProgress,0,.5)).map(u=>u.arrayBuffer());return t.onProgress==null?await Promise.all(i):await Nl(i,t.onProgress,.5,1)}function fg(r,t){var e;let o=t.fetchFunc==null?rt().platform.fetch:t.fetchFunc,n=0,s;return(e=t.onProgress)===null||e===void 0||e.call(t,0),new ReadableStream({pull:async a=>{for(var i;n<r.length;){s||(s=(await o(r[n],t.requestInit,{isBinary:!0})).body.getReader());let{done:p,value:c}=await s.read();if(p){n++,s=void 0,(i=t.onProgress)===null||i===void 0||i.call(t,n/r.length);continue}a.enqueue(c);return}a.close()}})}async function dg(r,t="",e,o){return Tl(a=>wl(a,{requestInit:o}))(r,t,e)}function Tl(r){return async(t,e="",o)=>{let n=t.map(()=>!1),s={},a=o!=null?o.map(()=>!1):[],i=[];if(t.forEach((f,h)=>{let x=0;f.weights.forEach(d=>{let b="quantization"in d?d.quantization.dtype:d.dtype,k=yr[b]*ut(d.shape),I=()=>{n[h]=!0,s[h]==null&&(s[h]=[]),s[h].push({manifestEntry:d,groupOffset:x,sizeBytes:k})};o!=null?o.forEach((v,E)=>{v===d.name&&(I(),a[E]=!0)}):I(),i.push(d.name),x+=k})}),!a.every(f=>f)){let f=o.filter((h,x)=>!a[x]);throw new Error("Could not find weights in manifest with names: "+"".concat(f.join(", "),". \n")+"Manifest JSON has weights with names: "+"".concat(i.join(", "),"."))}let p=n.reduce((f,h,x)=>(h&&f.push(x),f),[]),c=[];p.forEach(f=>{t[f].paths.forEach(h=>{let x=e+(e.endsWith("/")?"":"/")+h;c.push(x)})});let l=await r(c),u={},m=0;return p.forEach(f=>{let h=t[f].paths.length,x=new te(l.slice(m,m+h));s[f].forEach(b=>{let k=x.slice(b.groupOffset,b.groupOffset+b.sizeBytes),I=vi(k,[b.manifestEntry]);for(let v in I)u[v]=I[v]}),m+=h}),u}}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ik="application/octet-stream",kk="application/json",Ns=class{constructor(t,e){if(this.DEFAULT_METHOD="POST",e==null&&(e={}),this.weightPathPrefix=e.weightPathPrefix,this.weightUrlConverter=e.weightUrlConverter,e.fetchFunc!=null?(S(typeof e.fetchFunc=="function",()=>"Must pass a function that matches the signature of `fetch` (see https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API)"),this.fetch=e.fetchFunc):this.fetch=rt().platform.fetch,S(t!=null&&t.length>0,()=>"URL path for http must not be null, undefined or empty."),Array.isArray(t)&&S(t.length===2,()=>"URL paths for http must have a length of 2, "+"(actual length is ".concat(t.length,").")),this.path=t,e.requestInit!=null&&e.requestInit.body!=null)throw new Error("requestInit is expected to have no pre-existing body, but has one.");this.requestInit=e.requestInit||{},this.loadOptions=e}async save(t){if(t.modelTopology instanceof ArrayBuffer)throw new Error("BrowserHTTPRequest.save() does not support saving model topology in binary formats yet.");let e=Object.assign({method:this.DEFAULT_METHOD},this.requestInit);e.body=new FormData;let o=[{paths:["./model.weights.bin"],weights:t.weightSpecs}],n=Ai(t,o);if(e.body.append("model.json",new Blob([JSON.stringify(n)],{type:kk}),"model.json"),t.weightData!=null){let a=te.join(t.weightData);e.body.append("model.weights.bin",new Blob([a],{type:Ik}),"model.weights.bin")}let s=await this.fetch(this.path,e);if(s.ok)return{modelArtifactsInfo:Ze(t),responses:[s]};throw new Error("BrowserHTTPRequest.save() failed due to HTTP response status "+"".concat(s.status,"."))}async loadModelJSON(){let t=await this.fetch(this.path,this.requestInit);if(!t.ok)throw new Error("Request to ".concat(this.path," failed with status code ")+"".concat(t.status,". Please verify this URL points to ")+"the model JSON of the model to load.");let e;try{e=await t.json()}catch{let a="Failed to parse model JSON of response from ".concat(this.path,".");throw this.path.endsWith(".pb")?a+=" Your path contains a .pb file extension. Support for .pb models have been removed in TensorFlow.js 1.0 in favor of .json models. You can re-convert your Python TensorFlow model using the TensorFlow.js 1.0 conversion scripts or you can convert your.pb models with the 'pb2json'NPM script in the tensorflow/tfjs-converter repository.":a+=" Please make sure the server is serving valid JSON for this request.",new Error(a)}let o=e.modelTopology,n=e.weightsManifest;if(o==null&&n==null)throw new Error("The JSON from HTTP path ".concat(this.path," contains neither model ")+"topology or manifest for weights.");return e}async load(){if(this.loadOptions.streamWeights)return this.loadStream();let t=await this.loadModelJSON();return Vo(t,e=>this.loadWeights(e))}async loadStream(){let t=await this.loadModelJSON(),e=await this.getWeightUrls(t.weightsManifest),o=us(t.weightsManifest),n=()=>fg(e,this.loadOptions);return Object.assign(Object.assign({},t),{weightSpecs:o,getWeightStream:n})}async getWeightUrls(t){let e=Array.isArray(this.path)?this.path[1]:this.path,[o,n]=vk(e),s=this.weightPathPrefix||o,a=[],i=[];for(let p of t)for(let c of p.paths)this.weightUrlConverter!=null?i.push(this.weightUrlConverter(c)):a.push(s+c+n);return this.weightUrlConverter&&a.push(...await Promise.all(i)),a}async loadWeights(t){let e=await this.getWeightUrls(t),o=us(t),n=await wl(e,this.loadOptions);return[o,n]}};Ns.URL_SCHEME_REGEX=/^https?:\/\//;function vk(r){let t=r.lastIndexOf("/"),e=r.lastIndexOf("?"),o=r.substring(0,t),n=e>t?r.substring(e):"";return[o+"/",n]}function $p(r){return r.match(Ns.URL_SCHEME_REGEX)!=null}var hg=(r,t)=>{if(typeof fetch>"u"&&(t==null||t.fetchFunc==null))return null;{let e=!0;if(Array.isArray(r)?e=r.every(o=>$p(o)):e=$p(r),e)return Cp(r,t)}return null};Kt.registerSaveRouter(hg);Kt.registerLoadRouter(hg);function Cp(r,t){return new Ns(r,t)}function gg(r,t){return Cp(r,t)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ws=class{constructor(t){this.modelArtifacts=t}load(){return this.modelArtifacts}},Dp=class{constructor(t){this.saveHandler=t}save(t){return this.saveHandler(t)}},Sl=class{constructor(t){t.load&&(this.load=()=>Promise.resolve(t.load())),t.save&&(this.save=e=>Promise.resolve(t.save(e)))}};function yg(r,t,e,o){let n=arguments;return new Sl(Il(...n))}function Il(r,t,e,o){return arguments.length===1?r.modelTopology!=null||r.weightSpecs!=null?new ws(r):(console.warn("Please call tf.io.fromMemory() with only one argument. The argument should be of type ModelArtifacts. The multi-argument signature of tf.io.fromMemory() has been deprecated and will be removed in a future release."),new ws({modelTopology:r})):(console.warn("Please call tf.io.fromMemory() with only one argument. The argument should be of type ModelArtifacts. The multi-argument signature of tf.io.fromMemory() has been deprecated and will be removed in a future release."),new ws({modelTopology:r,weightSpecs:t,weightData:e,trainingConfig:o}))}function xg(r){return new Dp(r)}function bg(r){return new Dp(r)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ek(r,t){let e=r.shape.length,o=t.shape.length;if(e<1)throw new Error("tf.gatherND() expects the input to be rank 1 or higher,"+" but the rank was ".concat(e,"."));if(o<1)throw new Error("tf.gatherND() expects the indices to be rank 1 or higher,"+" but the rank was ".concat(o,"."));if(t.dtype!=="int32")throw new Error("tf.gatherND() expects the indices to be int32 type,"+" but the dtype was ".concat(t.dtype,"."));if(t.shape[o-1]>e)throw new Error("index innermost dimension length must be <= tensor rank; saw: "+"".concat(t.shape[o-1]," vs. ").concat(e));if(ut(r.shape)===0)throw new Error("Requested more than 0 entries, but input is empty."+" Input shape: ".concat(r.shape,"."));let n=t.shape,s=n[n.length-1],a=1;for(let u=0;u<n.length-1;++u)a*=n[u];let i=r.shape,p=n.slice();p.pop();let c=1;for(let u=s;u<e;++u)c*=i[u],p.push(i[u]);let l=[...Ye(r.shape).map(u=>u/c),1].slice(0,s);return[p,a,c,l]}var Be={};Et(Be,{assertParamsValid:()=>$k,computeFlatOffset:()=>Ok,computeOutShape:()=>Dk,getNormalizedAxes:()=>Fk,isSliceContinous:()=>_k,maskToAxes:()=>Ck,parseSliceParams:()=>Rk,sliceInfo:()=>Mk,startForAxis:()=>Eg,startIndicesWithElidedDims:()=>Ig,stopForAxis:()=>Ag,stopIndicesWithElidedDims:()=>kg,stridesForAxis:()=>vg,stridesWithElidedDims:()=>wg});/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var kl=-2,Ak=-1;function $k(r,t,e){let o=r.shape.length;S(o===t.length,()=>"Error in slice".concat(o,"D: Length of begin ").concat(t," must ")+"match the rank of the array (".concat(o,").")),S(o===e.length,()=>"Error in slice".concat(o,"D: Length of size ").concat(e," must ")+"match the rank of the array (".concat(o,")."));for(let n=0;n<o;++n)S(t[n]+e[n]<=r.shape[n],()=>"Error in slice".concat(o,"D: begin[").concat(n,"] + size[").concat(n,"] ")+"(".concat(t[n]+e[n],") would overflow input.shape[").concat(n,"] (").concat(r.shape[n],")"))}function Ck(r){let t=[],e=0;for(;r>0;)r&1&&t.push(e),r/=2,e++;return t}function Dk(r,t,e){let o=[];for(let n=0;n<r.length;n++)o[n]=Math.ceil((t[n]-r[n])/e[n]);return o}function wg(r,t,e,o){let n=[...r];for(let s=n.length;s<o.length;s++)n.push(1);for(let s=0;s<e;s++)s===0?n[t]=1:(n.splice(t,0,1),n.pop());return n}function Tg(r,t,e){return e<=r?e:e-(t-1)}function Sg(r,t){let e=[];for(let o=0;o<r;o++)e.push(t+o);return e}function Fk(r,t,e,o,n,s,a,i,p){let c=r.length,l=new Array(c),u=new Array(c),m=new Array(c);if(t.length&&e>0){let f=t[0],h=e+1;l=Ig(a,f,h,o,r),u=kg(i,f,h,n,r),m=wg(s,f,h,r)}else for(let f=0;f<c;f++)l[f]=Eg(a,o,s,r,f,p),u[f]=Ag(i,n,s,r,f,p),m[f]=vg(s,f,p);return{begin:l,end:u,strides:m}}function Ig(r,t,e,o,n){let s=[...n],a=Sg(e,t);for(let i=0;i<s.length;i++)if(a.indexOf(i)>-1)s[i]=0;else{let p=Tg(t,e,i),c=o[p];r&1<<p&&(c=0),s[i]=c}return s}function kg(r,t,e,o,n){let s=[...n],a=Sg(e,t);for(let i=0;i<s.length;i++)if(a.indexOf(i)>-1)s[i]=Number.MAX_SAFE_INTEGER;else{let p=Tg(t,e,i),c=o[p];r&1<<p&&(c=Number.MAX_SAFE_INTEGER),s[i]=c}for(let i=0;i<s.length;i++){let p=n[i];s[i]<0&&(s[i]+=p),s[i]=So(0,s[i],n[i])}return s}function vg(r,t,e){let o=r[t];return(e&1<<t||o==null)&&(o=1),o}function Eg(r,t,e,o,n,s){let a=t[n],i=e[n]||1;(r&1<<n||s&1<<n||a==null)&&(i>0?a=Number.MIN_SAFE_INTEGER:a=Number.MAX_SAFE_INTEGER);let p=o[n];return a<0&&(a+=p),a=So(0,a,p-1),a}function Ag(r,t,e,o,n,s){let a=t[n],i=e[n]||1;(r&1<<n||s&1<<n||a==null)&&(i>0?a=Number.MAX_SAFE_INTEGER:a=Number.MIN_SAFE_INTEGER);let p=o[n];return a<0&&(a+=p),i>0?a=So(0,a,p):a=So(-1,a,p-1),a}function _k(r,t,e){let o=e.length;for(let n=0;n<e.length;n++)if(e[n]>1){o=n;break}for(let n=o+1;n<e.length;n++)if(t[n]>0||e[n]!==r[n])return!1;return!0}function Ok(r,t){let e=r.length>0?r[r.length-1]:1;for(let o=0;o<r.length-1;o++)e+=r[o]*t[o];return e}function Rk(r,t,e){let o,n=r.shape.length;typeof t=="number"?o=[t,...new Array(n-1).fill(0)]:t.length<n?o=t.concat(new Array(n-t.length).fill(0)):o=t.slice(),o.forEach(a=>{S(a!==-1,()=>"slice() does not support negative begin indexing.")});let s;return e==null?s=new Array(n).fill(-1):typeof e=="number"?s=[e,...new Array(n-1).fill(-1)]:e.length<n?s=e.concat(new Array(n-e.length).fill(-1)):s=e,s=s.map((a,i)=>a>=0?a:(S(a===-1,()=>"Negative size values should be exactly -1 but got "+"".concat(a," for the slice() size at index ").concat(i,".")),r.shape[i]-o[i])),[o,s]}function Mk(r,t,e,o,n,s,a,i,p){let c;if(o==null?(c=new Array(t.length),c.fill(1)):c=o,a!=null&&(a&a-1)!==0)throw new Error("Multiple ellipses in slice is not allowed.");let l=!1,u={dims:c.length,numAddAxisAfterEllipsis:0,begin:t.slice(),end:e.slice(),strides:c.slice(),beginMask:n,endMask:s,ellipsisMask:a,newAxisMask:i,shrinkAxisMask:p};for(let I=0;I<u.dims;I++)l&&(1<<I&i)!==0&&u.numAddAxisAfterEllipsis++,1<<I&a&&(l=!0);l||(u.ellipsisMask|=1<<u.dims,u.dims++);let m={dims:r.length,beginMask:0,endMask:0,beginValid:!1,endValid:!1};Pk(u,m);let f=!0,h=!0,x=!0,d=[],b=[];for(let I=0;I<r.length;++I){if(m.strides[I]===0)throw Error("strides[".concat(I,"] must be non-zero"));let v=!!(m.shrinkAxisMask&1<<I),E=r[I];if(E===-1){d.push(v?1:-1);continue}let A=[m.beginMask&1<<I,m.endMask&1<<I],$=[m.strides[I]>0?0:-1,m.strides[I]>0?E:E-1];if(v&&m.strides[I]<=0)throw Error("only stride 1 allowed on non-range indexing.");x=x&&m.strides[I]===1;let D=!!(m.beginMask&1<<I&&m.endMask&1<<I);if(m.beginValid&&m.endValid){if(v){let z=m.begin[I]<0?E+m.begin[I]:m.begin[I];if(m.begin[I]=z,m.end[I]=m.begin[I]+1,z<0||z>=E)throw Error("slice index ".concat(m.begin[I]," of dimension ").concat(I," out of bounds."))}else m.begin[I]=Ng(m.begin[I],0,m.strides[I],E,A,$),m.end[I]=Ng(m.end[I],1,m.strides[I],E,A,$);let R=m.strides[I]===1&&m.begin[I]===0&&m.end[I]===E;f=f&&R,h=h&&(I===0&&m.strides[I]===1||R)}else f=f&&m.strides[I]===1&&D,h=h&&(I===0&&m.strides[I]===1||D);let _,O=!1;if(m.beginValid&&m.endValid?(_=m.end[I]-m.begin[I],O=!0):v?(_=1,O=!0):D&&E>=0&&(m.strides[I]<0?_=-E:_=E,O=!0),O){let R;_===0||_<0!=m.strides[I]<0?R=0:R=Math.trunc(_/m.strides[I])+(_%m.strides[I]!==0?1:0),d.push(R)}else d.push(-1)}for(let I=0;I<m.finalShapeGatherIndices.length;++I){let v=m.finalShapeGatherIndices[I];v>=0?b.push(d[v]):v===kl&&b.push(1)}return{finalShapeSparse:b.filter((I,v)=>m.finalShapeGatherIndices[v]!==kl),finalShape:b,isIdentity:f,sliceDim0:h,isSimpleSlice:x,begin:m.begin,end:m.end,strides:m.strides}}function Pk(r,t){t.beginMask=0,t.endMask=0,t.shrinkAxisMask=0;let e=0;t.beginValid=r.begin!=null,t.endValid=r.end!=null,t.begin=new Array(t.dims),t.end=new Array(t.dims),t.strides=new Array(t.dims),t.finalShapeGatherIndices=[],t.finalShapeGatherIndicesSparse=[],t.inputShapeGatherIndicesSparse=new Array(t.dims);for(let o=0;o<r.dims;o++)if(1<<o&r.ellipsisMask){let n=Math.min(t.dims-(r.dims-o)+1+r.numAddAxisAfterEllipsis,t.dims);for(;e<n;e++)t.begin[e]=0,t.end[e]=0,t.strides[e]=1,t.beginMask|=1<<e,t.endMask|=1<<e,t.finalShapeGatherIndices.push(e),t.finalShapeGatherIndicesSparse.push(-1),t.inputShapeGatherIndicesSparse[e]=o}else if(1<<o&r.newAxisMask)t.finalShapeGatherIndices.push(kl),t.finalShapeGatherIndicesSparse.push(-1);else{if(e===t.begin.length)throw Error("Index out of range using input dim ".concat(e,"; input ")+"has only ".concat(t.dims," dims, ").concat(t.begin.length,"."));r.begin!=null&&(t.begin[e]=r.begin[o]),r.end!=null&&(t.end[e]=r.end[o]),t.strides[e]=r.strides[o],r.beginMask&1<<o&&(t.beginMask|=1<<e),r.endMask&1<<o&&(t.endMask|=1<<e),r.shrinkAxisMask&1<<o?(t.finalShapeGatherIndices.push(Ak),t.finalShapeGatherIndicesSparse.push(-1),t.shrinkAxisMask|=1<<e):(t.finalShapeGatherIndices.push(e),t.finalShapeGatherIndicesSparse.push(o)),t.inputShapeGatherIndicesSparse[e]=o,e++}}function Ng(r,t,e,o,n,s){if(n[t])return e>0?s[t]:s[t+1&1];{let a=r<0?o+r:r;return a<s[0]?s[0]:a>s[1]?s[1]:a}}var C={};Et(C,{ERF_A1:()=>tv,ERF_A2:()=>ev,ERF_A3:()=>rv,ERF_A4:()=>ov,ERF_A5:()=>nv,ERF_P:()=>Qk,PARALLELIZE_THRESHOLD:()=>Fp,RowPartitionType:()=>pr,SELU_SCALE:()=>Jk,SELU_SCALEALPHA:()=>Zk,applyActivation:()=>bo,assertAndGetBroadcastShape:()=>wt,assertAxesAreInnerMostDims:()=>DT,assertParamsConsistent:()=>Bk,assignToTypedArray:()=>lv,axesAreInnerMostDims:()=>tl,calculateShapes:()=>zI,checkEinsumDimSizes:()=>gv,checkPadOnDimRoundingMode:()=>Wt,combineLocations:()=>_f,combineRaggedTensorToTensorShapes:()=>zk,complexWithEvenIndex:()=>iv,complexWithOddIndex:()=>pv,computeConv2DInfo:()=>io,computeConv3DInfo:()=>Jm,computeDefaultPad:()=>Yc,computeDilation2DInfo:()=>$w,computeOptimalWindowSize:()=>qk,computeOutAndReduceShapes:()=>CT,computeOutShape:()=>Vk,computePool2DInfo:()=>Xc,computePool3DInfo:()=>Cw,convertConv2DDataFormat:()=>Qm,decodeEinsumEquation:()=>dv,eitherStridesOrDilationsAreOne:()=>se,expandShapeToKeepDim:()=>br,exponent:()=>mv,exponents:()=>uv,fromStringArrayToUint8:()=>Pv,fromUint8ToStringArray:()=>Mv,getAxesPermutation:()=>FT,getBroadcastDims:()=>Af,getComplexWithIndex:()=>cv,getEinsumComputePath:()=>yv,getEinsumPermutation:()=>hv,getFusedBiasGradient:()=>xo,getFusedDyActivation:()=>yo,getImageCenter:()=>Hk,getInnerMostAxes:()=>OT,getPermuted:()=>Kk,getRaggedRank:()=>Gk,getReductionAxes:()=>Bi,getReshaped:()=>Uk,getReshapedPermuted:()=>jk,getRowPartitionTypesHelper:()=>Lk,getSliceBeginCoords:()=>Xk,getSliceSize:()=>Yk,getSparseFillEmptyRowsIndicesDenseShapeMismatch:()=>wv,getSparseFillEmptyRowsNegativeIndexErrorMessage:()=>Tv,getSparseFillEmptyRowsOutOfRangeIndexErrorMessage:()=>Sv,getSparseReshapeEmptyTensorZeroOutputDimErrorMessage:()=>vv,getSparseReshapeInputOutputMismatchErrorMessage:()=>Av,getSparseReshapeInputOutputMultipleErrorMessage:()=>Ev,getSparseReshapeMultipleNegativeOneOutputDimErrorMessage:()=>Iv,getSparseReshapeNegativeOutputDimErrorMessage:()=>kv,getSparseSegmentReductionIndicesOutOfRangeErrorMessage:()=>Fv,getSparseSegmentReductionNegativeSegmentIdsErrorMessage:()=>$v,getSparseSegmentReductionNonIncreasingSegmentIdsErrorMessage:()=>Cv,getSparseSegmentReductionSegmentIdOutOfRangeErrorMessage:()=>Dv,getUndoAxesPermutation:()=>_T,isIdentityPermutation:()=>xv,log:()=>IN,mergeRealAndImagArrays:()=>sv,prepareAndValidate:()=>Ek,prepareSplitSize:()=>Nv,segment_util:()=>El,shouldFuse:()=>No,slice_util:()=>Be,splitRealAndImagArrays:()=>av,stridesOrDilationsArePositive:()=>tr,tupleValuesAreOne:()=>ao,upcastType:()=>Ae,validateDefaultValueShape:()=>Wk,validateInput:()=>xs,validateUpdateShape:()=>ih,warn:()=>hr});/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Bk(r,t){let e=r[0].length;r.forEach((n,s)=>{S(n.length===e,()=>"Error in concat".concat(e,"D: rank of tensors[").concat(s,"] must be the same ")+"as the rank of the rest (".concat(e,")"))}),S(t>=0&&t<e,()=>"Error in concat".concat(e,"D: axis must be between 0 and ").concat(e-1,"."));let o=r[0];r.forEach((n,s)=>{for(let a=0;a<e;a++)S(a===t||n[a]===o[a],()=>"Error in concat".concat(e,"D: Shape of tensors[").concat(s,"] (").concat(n,") ")+"does not match the shape of the rest (".concat(o,") ")+"along the non-concatenated axis ".concat(s,"."))})}function Vk(r,t){let e=r[0].slice();for(let o=1;o<r.length;o++)e[t]+=r[o][t];return e}/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var pr;(function(r){r[r.FIRST_DIM_SIZE=0]="FIRST_DIM_SIZE",r[r.VALUE_ROWIDS=1]="VALUE_ROWIDS",r[r.ROW_LENGTHS=2]="ROW_LENGTHS",r[r.ROW_SPLITS=3]="ROW_SPLITS",r[r.ROW_LIMITS=4]="ROW_LIMITS",r[r.ROW_STARTS=5]="ROW_STARTS"})(pr||(pr={}));function zk(r,t,e){let o=new Array;if(e==null&&t==null)return o;if(t==null)for(;o.length<r+e.length;)o.push(-1);else o=t.slice();if(e==null)return o;if(r+e.length!==o.length)throw new Error("rt input.shape and shape=".concat(t," are incompatible: rt input.rank = ").concat(r+e.length,", but shape.rank = ").concat(o.length));for(let n=1;n<e.length;++n){let s=e[n],a=o[o.length-e.length+n],i=o[a];if(s>=0)if(i>=0){if(i!==s)throw new Error("rt input.shape and shape=".concat(t," are incompatible: rt input.shape[").concat(n+r,"] = ").concat(s," but shape[").concat(n+r,"] = ").concat(i))}else o[a]=s}return o}function Lk(r){let t={FIRST_DIM_SIZE:pr.FIRST_DIM_SIZE,VALUE_ROWIDS:pr.VALUE_ROWIDS,ROW_LENGTHS:pr.ROW_LENGTHS,ROW_SPLITS:pr.ROW_SPLITS,ROW_LIMITS:pr.ROW_LIMITS,ROW_STARTS:pr.ROW_STARTS},e=[];for(let o of r)if(o in t)e.push(t[o]);else break;return e}function Gk(r){return r.length===0?0:r[0]===pr.FIRST_DIM_SIZE?r.length-1:r.length}function Wk(r,t){if(r==null||t==null)return;let e=r.length,o=t.length;if(e>=o)throw new Error("defaultValue.shape=".concat(r," and ragged tensor flatValues.shape=").concat(t,", are incompatible: defaultValue.rank = ").concat(e," must be less than ragged tensor input flatValues.rank = ").concat(o,")"));for(let n=0;n<Math.min(e,o-1);++n){let s=r[n],a=t[n+1];if(s>=0&&a>=0&&s!==1&&s!==a)throw new Error("defaultValue.shape=".concat(r,", and ragged tensor input flatValues.shape=").concat(t," are incompatible: defaultValue.shape[").concat(n-r.length,"] = ").concat(s," but ragged tensor input.flatValues.shape[").concat(n-r.length,"] = ").concat(a))}}/**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Fp=30;function qk(r){return r<=Fp?r:Eo(r,Math.floor(Math.sqrt(r)))}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Hk(r,t,e){let o=e*(typeof r=="number"?r:r[0]),n=t*(typeof r=="number"?r:r[1]);return[o,n]}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Uk(r,t,e,o=!0){let n=[];if(o)n=n.concat(t.slice(0)),n.push(r[0]/e),n=n.concat(r.slice(1));else{n=n.concat(r[0]);let s=t.length;for(let a=0;a<s;++a)n=n.concat([r[a+1]/t[a],t[a]]);n=n.concat(r.slice(s+1))}return n}function Kk(r,t,e=!0){let o=[];if(e){o.push(t);for(let n=t+1;n<r;++n)n<=2*t?(o.push(n),o.push(n-(t+1))):o.push(n)}else{let n=[],s=[];for(let a=1;a<r;++a)a>=t*2+1||a%2===1?s.push(a):n.push(a);o.push(...n),o.push(0),o.push(...s)}return o}function jk(r,t,e,o=!0){let n=[];o?n.push(r[0]/e):n.push(r[0]*e);for(let s=1;s<r.length;++s)s<=t.length?o?n.push(t[s-1]*r[s]):n.push(r[s]/t[s-1]):n.push(r[s]);return n}function Xk(r,t){let e=[0];for(let o=0;o<t;++o)e.push(r[o][0]);return e}function Yk(r,t,e){let o=r.slice(0,1);for(let n=0;n<e;++n)o.push(r[n+1]-t[n][0]-t[n][1]);return o}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Zk=1.7580993408473768,Jk=1.0507009873554805;/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Qk=.3275911,tv=.254829592,ev=-.284496736,rv=1.421413741,ov=-1.453152027,nv=1.061405429;/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sv(r,t){if(r.length!==t.length)throw new Error("Cannot merge real and imag arrays of different lengths. real:"+"".concat(r.length,", imag: ").concat(t.length,"."));let e=new Float32Array(r.length*2);for(let o=0;o<e.length;o+=2)e[o]=r[o/2],e[o+1]=t[o/2];return e}function av(r){let t=new Float32Array(r.length/2),e=new Float32Array(r.length/2);for(let o=0;o<r.length;o+=2)t[o/2]=r[o],e[o/2]=r[o+1];return{real:t,imag:e}}function iv(r){let t=Math.ceil(r.length/4),e=new Float32Array(t),o=new Float32Array(t);for(let n=0;n<r.length;n+=4)e[Math.floor(n/4)]=r[n],o[Math.floor(n/4)]=r[n+1];return{real:e,imag:o}}function pv(r){let t=Math.floor(r.length/4),e=new Float32Array(t),o=new Float32Array(t);for(let n=2;n<r.length;n+=4)e[Math.floor(n/4)]=r[n],o[Math.floor(n/4)]=r[n+1];return{real:e,imag:o}}function cv(r,t){let e=r[t*2],o=r[t*2+1];return{real:e,imag:o}}function lv(r,t,e,o){r[o*2]=t,r[o*2+1]=e}function uv(r,t){let e=new Float32Array(r/2),o=new Float32Array(r/2);for(let n=0;n<Math.ceil(r/2);n++){let s=(t?2:-2)*Math.PI*(n/r);e[n]=Math.cos(s),o[n]=Math.sin(s)}return{real:e,imag:o}}function mv(r,t,e){let o=(e?2:-2)*Math.PI*(r/t),n=Math.cos(o),s=Math.sin(o);return{real:n,imag:s}}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var vl="->",fv=/->/g,$g=",",Cg="...";function dv(r,t){r=r.replace(/\s/g,"");let e=(r.length-r.replace(fv,"").length)/vl.length;if(e<1)throw new Error("Equations without an arrow are not supported.");if(e>1)throw new Error('Equation must contain exactly one arrow ("'.concat(vl,'").'));let[o,n]=r.split(vl);S(o.indexOf(Cg)===-1,()=>'The ellipsis notation ("'.concat(Cg,'") is not supported yet.'));let s=o.split($g),a=s.length;if(t!==a)throw new Error("Expected ".concat(a," input tensors, received ").concat(t));if(a>2)throw new Error("Support for more than 2 input tensors is not implemented yet.");let i=[];for(let m=0;m<n.length;++m){let f=n[m];if(!s.some(h=>h.indexOf(f)!==-1))throw new Error("Output subscripts contain the label ".concat(f," ")+"not present in the input subscripts.");i.indexOf(f)===-1&&i.push(f)}for(let m=0;m<o.length;++m){let f=o[m];i.indexOf(f)===-1&&f!==$g&&i.push(f)}let p=new Array(s.length);for(let m=0;m<a;++m){if(new Set(s[m].split("")).size!==s[m].length)throw new Error("Found duplicate axes in input component ".concat(s[m],". ")+"Support for duplicate axes in input is not implemented yet.");p[m]=[];for(let f=0;f<s[m].length;++f)p[m].push(i.indexOf(s[m][f]))}let c=i.length,l=n.length,u=[];for(let m=l;m<c;++m)u.push(m);return{allDims:i,summedDims:u,idDims:p}}function hv(r,t){let e=new Array(r);e.fill(-1);for(let n=0;n<t.length;++n)e[t[n]]=n;let o=[];for(let n=0;n<r;++n)e[n]===-1&&o.push(n);return e=e.filter(n=>n!==-1),{permutationIndices:e,expandDims:o}}function gv(r,t,e){let o=new Array(r);for(let n=0;n<e.length;++n){let s=e[n].shape;for(let a=0;a<t[n].length;++a)o[t[n][a]]===void 0?o[t[n][a]]=s[a]:S(o[t[n][a]]===s[a],()=>"Expected dimension ".concat(o[t[n][a]]," at axis ").concat(a," ")+"of input shaped ".concat(JSON.stringify(s),", ")+"but got dimension ".concat(s[a]))}}function yv(r,t){let e=r,o=[],n=0;r.length===0&&e.push(-1),n=r.length+1;for(let a=0;a<n;++a)o.push([]);let s=[];for(let a=0;a<e.length;++a){let i=e[a],p=bv(t,i);for(let c of p)s.indexOf(c)===-1&&(o[a].push(c),s.push(c))}return{path:e,steps:o}}function xv(r){return r.every((t,e)=>t===e)}function bv(r,t){let e=[];for(let o=0;o<r.length;++o)(r[o].length===0||r[o].indexOf(t)!==-1||t===-1)&&e.push(o);return e}function Nv(r,t,e=0){let o=[];if(typeof t=="number")S(r.shape[e]%t===0,()=>"Number of splits must evenly divide the axis."),o=new Array(t).fill(r.shape[e]/t);else{let n=t.reduce((a,i)=>(i===-1&&(a+=1),a),0);S(n<=1,()=>"There should be only one negative value in split array.");let s=t.indexOf(-1);if(s!==-1){let a=t.reduce((i,p)=>p>0?i+p:i);t[s]=r.shape[e]-a}S(r.shape[e]===t.reduce((a,i)=>a+i),()=>"The sum of sizes must match the size of the axis dimension."),o=t}return o}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function wv(r){return"Received SparseTensor with denseShape[0] = 0 but\n  indices.shape[0] = ".concat(r)}function Tv(r,t){return"indices(".concat(r,", 0) is invalid: ").concat(t," < 0")}function Sv(r,t,e){return"indices(".concat(r,", 0) is invalid: ").concat(t," >= ").concat(e)}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Iv(r,t){return"only one output dimension may be -1, not both ".concat(r," and ").concat(t)}function kv(r,t){return"size ".concat(r," must be non-negative, not ").concat(t)}function vv(){return"reshape cannot infer the missing input size for an empty tensor unless all specified input sizes are non-zero"}function Ev(r,t){let e=ut(r),o=ut(t);return"Input to reshape is a SparseTensor with ".concat(e,"\n  dense values, but the requested shape requires a multiple of ").concat(o,". inputShape=").concat(r," outputShape= ").concat(t)}function Av(r,t){let e=ut(r),o=ut(t);return"Input to reshape is a tensor with ".concat(e," dense values, but the requested shape has ").concat(o,". inputShape=").concat(r," outputShape=").concat(t)}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $v(){return"segment ids must be >= 0"}function Cv(){return"segment ids are not increasing"}function Dv(r,t){return"Segment id ".concat(r," out of range [0, ").concat(t,"), possibly because segmentIds input is not sorted.")}function Fv(r,t,e){return"Bad: indices[".concat(r,"] == ").concat(t," out of range [0, ").concat(e,")")}var El={};Et(El,{collectGatherOpShapeInfo:()=>Rv,computeOutShape:()=>Ov,segOpComputeOptimalWindowSize:()=>_v});/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _v(r,t){let e=!1,o;for(r<=Fp?(o=r,e=!0):o=Eo(r,Math.floor(Math.sqrt(r)));!e;)o>t||o===r?e=!0:o=Eo(r,o+1);return o}function Ov(r,t,e){let o=[],n=r.length;for(let s=0;s<n;s++)s!==t?o.push(r[s]):o.push(e);return o}function Rv(r,t,e,o){let n=t.shape.length,s=r.shape.length;if(o!==0&&(o<-n||o>n))throw new Error("Expect batchDims in the range of [-".concat(n,", ").concat(n,"], but got ").concat(o));if(o<0&&(o+=n),o>s)throw new Error("batchDims (".concat(o,") must be less than rank(x) (\n    ").concat(s,")."));if(e<o)throw new Error("batchDims (".concat(o,") must be less than or equal to axis (").concat(e,")."));for(let u=0;u<o;++u)if(r.shape[u]!==t.shape[u])throw new Error("x.shape[".concat(u,"]: ").concat(r.shape[u]," should be equal to indices.shape[").concat(u,"]: ").concat(t.shape[u],"."));let a=r.shape[e],i=[],p=1,c=1,l=1;for(let u=0;u<o;++u)i.push(r.shape[u]),p*=r.shape[u];for(let u=o;u<e;u++)i.push(r.shape[u]),c*=r.shape[u];for(let u=o;u<n;u++)i.push(t.shape[u]);for(let u=e+1;u<s;u++)i.push(r.shape[u]),l*=r.shape[u];return{batchSize:p,sliceSize:l,outerSize:c,dimSize:a,outputShape:i}}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Mv(r){try{return r.map(t=>Po(t))}catch(t){throw new Error("Failed to decode encoded string bytes into utf-8, error: ".concat(t))}}function Pv(r){return r.map(t=>Mo(t))}var cr={};Et(cr,{nonMaxSuppressionV3Impl:()=>bp,nonMaxSuppressionV4Impl:()=>Np,nonMaxSuppressionV5Impl:()=>wp,whereImpl:()=>dp});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 *//**
 * @license
 * Copyright 2020 Google Inc. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 *//**
 * @license
 * Copyright 2017 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */lg();/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function P(r,t){Array.isArray(r)||(r=[r]),r.forEach(e=>{e!=null&&w.assert(e.dtype!=="complex64",()=>"".concat(t," does not support complex64 tensors in the CPU backend."))})}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Vv=cr.whereImpl,Ss=class r extends Xr{nextDataId(){return r.nextDataId++}constructor(){super(),this.blockSize=48,this.firstUse=!0,this.data=new sn(this,Pc())}write(t,e,o){this.firstUse&&(this.firstUse=!1,rt().get("IS_NODE")&&C.warn("\n============================\nHi, looks like you are running TensorFlow.js in Node.js. To speed things up dramatically, install our node backend, visit https://github.com/tensorflow/tfjs-node for more details. \n============================"));let n={id:this.nextDataId()};return this.data.set(n,{values:t,dtype:o,refCount:1}),n}makeTensorInfo(t,e,o){let n;if(e==="string"&&o!=null&&o.length>0&&w.isString(o[0])){let s=o.map(a=>w.encodeString(a));n=this.write(s,t,e)}else n=this.write(o,t,e);return{dataId:n,shape:t,dtype:e}}refCount(t){return this.data.has(t)?this.data.get(t).refCount:0}incRef(t){let e=this.data.get(t);e.refCount++}decRef(t){if(this.data.has(t)){let e=this.data.get(t);e.refCount--}}move(t,e,o,n,s){this.data.set(t,{values:e,dtype:n,refCount:s})}numDataIds(){return this.data.numDataIds()}async read(t){return this.readSync(t)}readSync(t){let{dtype:e,complexTensorInfos:o}=this.data.get(t);if(e==="complex64"){let n=this.readSync(o.real.dataId),s=this.readSync(o.imag.dataId);return C.mergeRealAndImagArrays(n,s)}return w.convertBackendValuesAndArrayBuffer(this.data.get(t).values,e)}bufferSync(t){let e=this.readSync(t.dataId);if(t.dtype==="string")try{let o=e.map(n=>w.decodeString(n));return et(t.shape,t.dtype,o)}catch{throw new Error("Failed to decode encoded string bytes into utf-8")}return et(t.shape,t.dtype,e)}makeOutput(t,e,o){return Pc().makeTensorFromTensorInfo(this.makeTensorInfo(e,o,t),this)}disposeData(t,e=!1){if(this.data.has(t)){if(this.data.get(t).refCount--,!e&&this.data.get(t).refCount>0)return!1;let{complexTensorInfos:o}=this.data.get(t);o!=null&&(this.disposeData(o.real.dataId,!0),this.disposeData(o.imag.dataId,!0)),this.data.delete(t)}return!0}disposeIntermediateTensorInfo(t){this.disposeData(t.dataId)}async time(t){let e=w.now();return t(),{kernelMs:w.now()-e}}memory(){return{unreliable:!0,reasons:["The reported memory is an upper bound. Due to automatic garbage collection, the true allocated memory may be less."]}}where(t){P([t],"where");let e=this.readSync(t.dataId);return Vv(t.shape,e)}dispose(){}floatPrecision(){return 32}epsilon(){return super.epsilon()}};Ss.nextDataId=0;/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zv(r){let t=new Float32Array(r.length);for(let e=0;e<r.length;++e)t[e]=Math.abs(r[e]);return t}var Lv=r=>{let{x:t}=r.inputs,e=r.backend;P(t,"abs");let o=new Float32Array(w.sizeFromShape(t.shape)),n=e.data.get(t.dataId).values;return o=zv(n),e.makeOutput(o,t.shape,t.dtype)},Dg={kernelName:"Abs",backendName:"cpu",kernelFunc:Lv};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mt(r){return(t,e,o,n,s)=>{let a=C.assertAndGetBroadcastShape(t,e),i=a.length,p=w.computeStrides(a),c=w.sizeFromShape(a),l=w.getTypedArrayFromDType(s,c),u=t.length,m=e.length,f=w.computeStrides(t),h=w.computeStrides(e),x=C.getBroadcastDims(t,a),d=C.getBroadcastDims(e,a);if(x.length+d.length===0)for(let b=0;b<l.length;++b)l[b]=r(o[b%o.length],n[b%n.length]);else for(let b=0;b<l.length;++b){let k=w.indexToLoc(b,i,p),I=k.slice(-u);x.forEach($=>I[$]=0);let v=w.locToIndex(I,u,f),E=k.slice(-m);d.forEach($=>E[$]=0);let A=w.locToIndex(E,m,h);l[b]=r(o[v],n[A])}return[l,a]}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ut(r){let{inputs:t,backend:e}=r,{real:o,imag:n}=t,s=e.data.get(o.dataId).values,a=e.data.get(n.dataId).values,i=e.makeTensorInfo(o.shape,"complex64"),p=e.data.get(i.dataId);return p.complexTensorInfos={real:e.makeTensorInfo(o.shape,"float32",s),imag:e.makeTensorInfo(n.shape,"float32",a)},i}var Fg={kernelName:Ks,backendName:"cpu",kernelFunc:Ut};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Zo(r,t,e="float32"){if(e==="complex64"){let n=Zo(r,t,"float32"),s=Zo(r,t,"float32");return Ut({inputs:{real:n,imag:s},backend:r})}let o=w.makeZerosTypedArray(w.sizeFromShape(t),e);return r.makeTensorInfo(t,e,o)}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function oe(r){let{inputs:t,backend:e}=r,{x:o}=t;return e.incRef(o.dataId),{dataId:o.dataId,shape:o.shape,dtype:o.dtype}}var _g={kernelName:Co,backendName:"cpu",kernelFunc:oe};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ve(r){let{inputs:t,backend:e}=r,{input:o}=t,n=e.data.get(o.dataId).complexTensorInfos.real,s=e.data.get(n.dataId).values;return e.makeTensorInfo(n.shape,n.dtype,s)}var Og={kernelName:La,backendName:"cpu",kernelFunc:Ve};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Gv(r,t,e,o){if(o==="int32"){let n=Int32Array.from(r);return[t,"int32",n]}if(o==="bool"){let n=w.toTypedArray([0],e),[s,a]=mt((i,p)=>i!==p?1:0)(t,[],r,n,"bool");return[a,"bool",s]}throw new Error("Error in Cast: failed to cast ".concat(e," to ").concat(o))}function ze(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{dtype:s}=o;if(s==="complex64"){if(n.dtype==="complex64")return oe({inputs:{x:n},backend:e});let l=Zo(e,n.shape,n.dtype),u=ze({inputs:{x:n},backend:e,attrs:{dtype:"float32"}}),m=Ut({inputs:{real:u,imag:l},backend:e});return e.disposeIntermediateTensorInfo(l),e.disposeIntermediateTensorInfo(u),m}if(n.dtype==="complex64"){let l=Ve({inputs:{input:n},backend:e}),u=ze({inputs:{x:l},backend:e,attrs:{dtype:s}});return e.disposeIntermediateTensorInfo(l),u}if(!w.hasEncodingLoss(n.dtype,s)){let l=oe({inputs:{x:n},backend:e});return{dataId:l.dataId,shape:l.shape,dtype:s}}let a=e.data.get(n.dataId).values,[i,p,c]=Gv(a,n.shape,n.dtype,s);return e.makeTensorInfo(i,p,c)}var Rg={kernelName:$o,backendName:"cpu",kernelFunc:ze};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xt(r,t,e,o){return e==null?({inputs:n,backend:s})=>{let{a,b:i}=n,p=s;P([a,i],r);let c=p.data.get(a.dataId).values,l=p.data.get(i.dataId).values,u=a.dtype==="string"?C.fromUint8ToStringArray(c):c,m=a.dtype==="string"?C.fromUint8ToStringArray(l):l,f=o||a.dtype,[h,x]=t(a.shape,i.shape,u,m,f);return p.makeTensorInfo(x,f,h)}:({inputs:n,backend:s})=>{let{a,b:i}=n,p=s;if(a.dtype==="complex64"||i.dtype==="complex64"){let c=ze({inputs:{x:a},backend:p,attrs:{dtype:"complex64"}}),l=p.data.get(c.dataId),u=l.complexTensorInfos.real,m=l.complexTensorInfos.imag,f=p.data.get(u.dataId).values,h=p.data.get(m.dataId).values,x=ze({inputs:{x:i},backend:p,attrs:{dtype:"complex64"}}),d=p.data.get(x.dataId),b=d.complexTensorInfos.real,k=d.complexTensorInfos.imag,I=p.data.get(b.dataId).values,v=p.data.get(k.dataId).values,[E,A,$]=e(a.shape,i.shape,f,h,I,v),D=p.makeTensorInfo($,"float32",E),_=p.makeTensorInfo($,"float32",A),O=Ut({inputs:{real:D,imag:_},backend:p});return p.disposeIntermediateTensorInfo(c),p.disposeIntermediateTensorInfo(x),p.disposeIntermediateTensorInfo(D),p.disposeIntermediateTensorInfo(_),O}else{let c=p.data.get(a.dataId).values,l=p.data.get(i.dataId).values,u=o||a.dtype,[m,f]=t(a.shape,i.shape,c,l,u);return p.makeTensorInfo(f,u,m)}}}function Jo(r){return(t,e,o,n,s,a)=>{let i=C.assertAndGetBroadcastShape(t,e),p=w.sizeFromShape(i),c=i.length,l=w.computeStrides(i),u=w.getTypedArrayFromDType("float32",p),m=w.getTypedArrayFromDType("float32",p),f=C.getBroadcastDims(t,i),h=C.getBroadcastDims(e,i),x=C.mergeRealAndImagArrays(o,n),d=C.mergeRealAndImagArrays(s,a),b=t.length,k=w.computeStrides(t),I=e.length,v=w.computeStrides(e);if(f.length+h.length===0)for(let E=0;E<u.length;E++){let A=E%x.length,$=E%d.length,D=r(x[A*2],x[A*2+1],d[$*2],d[$*2+1]);u[E]=D.real,m[E]=D.imag}else for(let E=0;E<u.length;E++){let A=w.indexToLoc(E,c,l),$=A.slice(-b);f.forEach(z=>$[z]=0);let D=w.locToIndex($,b,k),_=A.slice(-I);h.forEach(z=>_[z]=0);let O=w.locToIndex(_,I,v),R=r(x[D*2],x[D*2+1],d[O*2],d[O*2+1]);u[E]=R.real,m[E]=R.imag}return[u,m,i]}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Wv=mt(((r,t)=>r+t)),qv=Jo(((r,t,e,o)=>({real:r+e,imag:t+o}))),lr=xt("Add",Wv,qv),Mg={kernelName:"Add",backendName:"cpu",kernelFunc:lr};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _p(r,t,e,o,n){let s=w.sizeFromShape(o),a=w.makeZerosTypedArray(n,e);for(let i=0;i<r.length;i++){let p=r[i];if(p<0)throw new Error("Input x must be non-negative!");p>=n||(s>0?a[p]+=t[i]:a[p]+=1)}return a}function Pg(r,t,e,o=!1){let n=r.shape[0],s=r.shape[1],a=et([n,e],t.dtype);for(let i=0;i<n;i++)for(let p=0;p<s;p++){let c=r.get(i,p);if(c<0)throw new Error("Input x must be non-negative!");c>=e||(o?a.set(1,i,c):t.size>0?a.set(a.get(i,c)+t.get(i,p),i,c):a.set(a.get(i,c)+1,i,c))}return a}/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Hv=mt(((r,t)=>r&t)),Uv=xt(yn,Hv),Bg={kernelName:yn,backendName:"cpu",kernelFunc:Uv};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function jt(r){return(t,e,o)=>{let n=w.getArrayFromDType(e,t.length);for(let s=0;s<t.length;++s)n[s]=r(t[s],o);return n}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ot(r,t,e){let o=jt(t);return xe(r,o,e)}function xe(r,t,e){return({inputs:o,attrs:n,backend:s})=>{let{x:a}=o;P(a,r);let i=s,p=i.data.get(a.dataId).values,c;if(a.dtype==="string"){if(!Array.isArray(p))throw new Error("String tensor's value was not an instance of Array");c=C.fromUint8ToStringArray(p)}else c=p;let l=e||a.dtype,u=t(c,l,n);return i.makeTensorInfo(a.shape,l,u)}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Kv=jt(r=>Math.ceil(r)),jv=xe(xn,Kv),Vg={kernelName:xn,backendName:"cpu",kernelFunc:jv};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zg(r,t,e,o){let n=w.getArrayFromDType(e,w.sizeFromShape(t));if(o&&e!=="string"){let s=0;r.forEach(a=>{let i=w.sizeFromShape(a.shape);n.set(a.vals,s),s+=i})}else{let s=0;r.forEach(a=>{let i=e==="string"?C.fromUint8ToStringArray(a.vals):a.vals,p=0;for(let c=0;c<a.shape[0];++c){let l=c*t[1]+s;for(let u=0;u<a.shape[1];++u)n[l+u]=i[p++]}s+=a.shape[1]})}return n}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Xv=mt((r,t)=>r===t?1:0),Al=xt(Tn,Xv,null,"bool"),Lg={kernelName:Tn,backendName:"cpu",kernelFunc:Al};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Yv=jt(r=>Math.exp(r)),$l=xe("Exp",Yv,"float32"),Gg={kernelName:"Exp",backendName:"cpu",kernelFunc:$l};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Zv=jt(r=>Math.expm1(r)),Jv=xe(Sn,Zv),Wg={kernelName:Sn,backendName:"cpu",kernelFunc:Jv};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Qv=jt(r=>Math.floor(r)),tE=xe(In,Qv),qg={kernelName:In,backendName:"cpu",kernelFunc:tE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var eE=mt((r,t)=>Math.floor(r/t)),rE=xt(kn,eE,null,"int32"),Hg={kernelName:kn,backendName:"cpu",kernelFunc:rE};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ug(r,t,e,o,n,s,a,i,p){let c=et([o,s],e);for(let l=0;l<o;l++){let u=[],m=0;for(let f=0;f<n;f++){let h=r[l*n+f];m+=h*a[f],u.push(h)}if(m<0||m>=p/s)throw new Error("Invalid indices: ".concat(u," does not index into ").concat(i));for(let f=0;f<s;f++)c.values[l*s+f]=t.get(...t.indexToLoc(m*s+f))}return c}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Kg(r,t,e){let o=et(e,r.dtype);for(let n=0;n<o.size;++n){let a=o.indexToLoc(n).slice(),i=a[0],p=a[2],c=t.locToIndex([i,p]);a[2]=t.values[c];let l=r.locToIndex(a);0<=l&&l<r.values.length&&(o.values[n]=r.values[l])}return o}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var oE=mt((r,t)=>r>t?1:0),nE=xt(vn,oE,null,"bool"),jg={kernelName:vn,backendName:"cpu",kernelFunc:nE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var sE=mt((r,t)=>r>=t?1:0),aE=xt(En,sE,null,"bool"),Xg={kernelName:En,backendName:"cpu",kernelFunc:aE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var iE=mt((r,t)=>r<t?1:0),pE=xt(Dn,iE,null,"bool"),Yg={kernelName:Dn,backendName:"cpu",kernelFunc:pE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var cE=mt((r,t)=>r<=t?1:0),lE=xt(Fn,cE,null,"bool"),Zg={kernelName:Fn,backendName:"cpu",kernelFunc:lE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Jg(r,t,e){let o=(t-r)/(e-1),n=w.makeZerosTypedArray(e,"float32");n[0]=r;for(let s=1;s<n.length;s++)n[s]=n[s-1]+o;return n}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var uE=jt(r=>Math.log(r)),mE=xe("Log",uE),Qg={kernelName:"Log",backendName:"cpu",kernelFunc:mE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ty(r,t,e,o){let n=w.getTypedArrayFromDType(o,w.sizeFromShape(e));for(let s=0;s<n.length;++s){let a=s*t,i=r[a];for(let p=0;p<t;++p){let c=r[a+p];(Number.isNaN(c)||c>i)&&(i=c)}n[s]=i}return n}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var fE=mt(((r,t)=>Math.max(r,t))),dE=xt(Pn,fE),ey={kernelName:Pn,backendName:"cpu",kernelFunc:dE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var hE=mt(((r,t)=>Math.min(r,t))),gE=xt(Bn,hE),ry={kernelName:Bn,backendName:"cpu",kernelFunc:gE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Cl=mt(((r,t)=>r*t)),yE=Jo(((r,t,e,o)=>({real:r*e-t*o,imag:r*o+t*e}))),wo=xt(Vn,Cl,yE),oy={kernelName:Vn,backendName:"cpu",kernelFunc:wo};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function xE(r,t,e){let o=w.createScalarValue(-1,e);return Cl([],t,o,r,e)}function bE(r){let{inputs:t,backend:e}=r,{x:o}=t;P(o,"neg");let n=e.data.get(o.dataId).values,[s,a]=xE(n,o.shape,o.dtype);return e.makeTensorInfo(a,o.dtype,s)}var ny={kernelName:"Neg",backendName:"cpu",kernelFunc:bE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var NE=mt(((r,t)=>r!==t?1:0)),wE=xt(zn,NE,null,"bool"),sy={kernelName:zn,backendName:"cpu",kernelFunc:wE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Op(r,t,e,o,n){let s=t.length,a=w.sizeFromShape(t),i=w.computeStrides(t),p=w.computeStrides(n),c=w.getTypedArrayFromDType(e,w.sizeFromShape(n));for(let l=0;l<a;++l){let u=w.indexToLoc(l,s,i),m=new Array(u.length);for(let h=0;h<m.length;h++)m[h]=u[o[h]];let f=w.locToIndex(m,s,p);c[f]=r[l]}return c}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _t(r){let{inputs:t,attrs:e,backend:o}=r,{x:n}=t,{perm:s}=e;P(n,"transpose");let a=n.shape.length,i=new Array(a);for(let u=0;u<i.length;u++)i[u]=n.shape[s[u]];let p=o.data.get(n.dataId).values,c=Op(p,n.shape,n.dtype,s,i);return{dataId:o.write(c,i,n.dtype),shape:i,dtype:n.dtype}}var ay={kernelName:Fo,backendName:"cpu",kernelFunc:_t};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function TE(r,t,e,o){let[n,s]=C.computeOutAndReduceShapes(r,o),a=Ae(t,"int32"),i=w.makeZerosTypedArray(w.sizeFromShape(n),a),p=w.sizeFromShape(s);for(let c=0;c<i.length;++c){let l=c*p,u=1;for(let m=0;m<p;++m)u*=e[l+m];i[c]=u}return{outVals:i,outShape:n,outDtype:a}}function SE(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o;P(n,"prod");let i=n.shape.length,p=w.parseAxisParam(s,n.shape),c=C.getAxesPermutation(p,i),l=p,u=n,m=[];c!=null&&(u=_t({inputs:{x:n},backend:e,attrs:{perm:c}}),m.push(u),l=C.getInnerMostAxes(l.length,i));let f=e.data.get(u.dataId).values,{outVals:h,outShape:x,outDtype:d}=TE(u.shape,u.dtype,f,l),b=x;return a&&(b=C.expandShapeToKeepDim(x,p)),m.forEach(k=>e.disposeIntermediateTensorInfo(k)),e.makeTensorInfo(b,d,h)}var iy={kernelName:Ma,backendName:"cpu",kernelFunc:SE};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function IE(r,t,e){r.forEach((o,n)=>{if(o<0||o>=e){let s=w.indexToLoc(n,t.length,w.computeStrides(t)).join(",");throw new Error("indices[".concat(s,"] = ").concat(o," is not in [0, ").concat(e,")"))}})}function kE(r,t){for(let e=0;e<r.length;++e){let o=r[e],n=e===r.length-1?t:r[e+1].length;if(o.length===0)throw new Error("Ragged splits may not be empty");if(o[0]<0)throw new Error("Ragged splits must be non-negative");if(o[o.length-1]>n)throw new Error("Ragged splits must not point past values");for(let s=1;s<o.length;++s)if(o[s-1]>o[s])throw new Error("Ragged splits must be sorted in ascending order")}}function vE(r,t,e,o){let n=[],s=0,a=t.length-1+e.length,i=new Array(a).fill(null).map(()=>[0]);kE(e,o);let p=1;for(let c=0;c<t.length-1;++c){p*=t[c];let l=t[c+1];for(let u=1;u<p+1;++u)i[c].push(u*l)}for(let c=0;c<r.length;++c){let l=r[c],u=r[c]+1;for(let m=0;m<e.length;++m){let f=e[m],h=m+t.length-1;if(h>=0){let x=i[h],d=x[x.length-1]-f[l];for(let b=l;b<u;++b)i[h].push(f[b+1]+d)}l=f[l],u=f[u]}u!==l&&(n.push([l,u]),s+=u-l)}return{outSplits:i,valueSlices:n,numValues:s}}function EE(r){let t=[];for(let e=0;e<r.length;++e){let o=r[e].length,n=w.getArrayFromDType("int32",o);t.push(n),r[e].forEach((s,a)=>n[a]=s)}return t}function py(r,t){let e=r.slice(0,t);for(;e.length<t;)e.push(1);for(let o=t;o<r.length;o++)e[t-1]*=r[o];return e}function AE(r,t,e,o,n,s){let a=py(t,2)[1],i=py(s,2)[1],p=0;for(let c of e)for(let l=c[0];l<c[1];++l){for(let u=0;u<o;++u)n[p*i+u]=r[l*a+u];++p}}function $E(r,t,e,o,n){let s=t.slice();s[0]=n;let a=w.getArrayFromDType(e,w.sizeFromShape(s)),i=r.length,p=i===0?0:i/t[0];return AE(r,t,o,p,a,s),[a,s]}function cy(r,t,e,o,n,s,a,i){if(r.length===0)throw new Error("paramsNestedSplits must be non empty");if(t[0].length===0)throw new Error("Split tensors must not be scalars");let p=t[0][0]-1;if(IE(s,a,p),o.length===0)throw new Error("params.rank must be nonzero");let c=o[0],{outSplits:l,valueSlices:u,numValues:m}=vE(s,a,r,c),f=EE(l),h=$E(e,o,n,u,m);return[f,h[0],h[1]]}/**
 * @license
 * Copyright 2022 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ly=2147483647;function uy(r,t,e,o,n,s,a){if(t.length>1)throw new Error("starts must be a scalar or vector");if(n.length>1)throw new Error("limits must be a scalar or vector");if(a.length>1)throw new Error("deltas must be a scalar or vector");let i=t.length===0,p=n.length===0,c=a.length===0,l=[];i||l.push(t[0]),p||l.push(n[0]),c||l.push(a[0]);for(let d=1;d<l.length;++d)if(l[d]!==l[d-1])throw new Error("starts, limits, and deltas must have the same shape");let u=l.length===0?1:l[0],m=w.getArrayFromDType("int32",u+1);m[0]=0;for(let d=0;d<u;++d){let b=i?r[0]:r[d],k=p?o[0]:o[d],I=c?s[0]:s[d];if(I===0)throw new Error("Requires delta != 0");let v;if(I>0&&k<b||I<0&&k>b)v=0;else if(v=Math.ceil(Math.abs((k-b)/I)),v>ly)throw new Error("Requires ((limit - start) / delta) <= ".concat(ly));m[d+1]=m[d]+v}let f=m[u],h=w.getArrayFromDType(e,f),x=0;for(let d=0;d<u;++d){let b=m[d+1]-m[d],k=i?r[0]:r[d],I=c?s[0]:s[d];for(let v=0;v<b;++v)h[x++]=k,k+=I}return[m,h]}/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Le=C.RowPartitionType,Dl=class r{constructor(t,e,o,n,s,a,i,p,c,l){this.shape=t,this.shapeShape=e,this.values=o,this.valuesShape=n,this.valuesDType=s,this.defaultValue=a,this.defaultValueShape=i,this.rowPartitionValues=p,this.rowPartitionValuesShapes=c,this.rowPartitionTypes=C.getRowPartitionTypesHelper(l),this.raggedRank=C.getRaggedRank(this.rowPartitionTypes)}getRowPartitionTypeByDimension(t){return this.rowPartitionTypes[0]===Le.FIRST_DIM_SIZE?this.rowPartitionTypes[t+1]:this.rowPartitionTypes[t]}getRowPartitionTensor(t){return this.rowPartitionTypes[0]===Le.FIRST_DIM_SIZE?this.rowPartitionValues[t+1]:this.rowPartitionValues[t]}getMaxWidth(t){let e=this.getRowPartitionTensor(t-1);switch(this.getRowPartitionTypeByDimension(t-1)){case Le.VALUE_ROWIDS:return r.getMaxWidthValueRowID(e);case Le.ROW_SPLITS:return r.getMaxWidthRowSplit(e);default:throw new Error("Cannot handle partition type ".concat(Le[this.getRowPartitionTypeByDimension(t-1)]))}}static getMaxWidthRowSplit(t){let e=t.length;if(e===0||e===1)return 0;let o=0;for(let n=0;n<e-1;++n){let s=t[n+1]-t[n];s>o&&(o=s)}return o}static getMaxWidthValueRowID(t){let e=t.length;if(e===0)return 0;let o=0,n=t[0],s=0;for(let a=1;a<e;++a){let i=t[a];i!==n&&(n=i,s=Math.max(a-o,s),o=a)}return Math.max(e-o,s)}tensorShapeFromTensor(t,e,o=!0){if(e.length===0){if(t[0]===-1)return[];throw new Error("The only valid scalar shape tensor is the fully unknown shape specified as -1.")}return fy(t,o)}calculateOutputSize(t){let e=this.valuesShape,o=this.defaultValueShape;C.validateDefaultValueShape(o,e);let n=this.tensorShapeFromTensor(this.shape,this.shapeShape),a=C.combineRaggedTensorToTensorShapes(this.raggedRank,n,e);a[0]<0&&(a[0]=t);for(let i=1;i<=this.raggedRank;++i)a[i]<0&&(a[i]=this.getMaxWidth(i));return a}calculateFirstParentOutputIndex(t,e,o){let n=Math.min(t,o),s=[],a=0;for(let i=0;i<n;++i,a+=e)s.push(a);for(let i=n;i<t;++i)s.push(-1);return w.assert(s.length===t,()=>"Final length of result must be equal to firstDimension."),s}calculateOutputIndexRowSplit(t,e,o,n){let s=t.length,a=[];for(let i=0;i<s-1;++i){let p=t[i+1]-t[i],c=Math.min(n,p),l=e[i];l===-1&&(c=0);for(let u=0;u<c;++u)a.push(l),l+=o;for(let u=0;u<p-c;++u)a.push(-1)}if(s>0&&a.length!==t[s-1])throw new Error("Invalid row split size.");return a}calculateOutputIndexValueRowID(t,e,o,n){let s=t.length,a=[];if(s===0)return[];let i=0,p=t[0];if(p>=e.length)throw new Error("Got currentValueRowId=".concat(p,", which is not less than ").concat(e.length));let c=e[p];a.push(c);for(let l=1;l<s;++l){let u=t[l];if(u===p)c>=0&&(++i,i<n?c+=o:c=-1);else{if(i=0,p=u,u>=e.length)throw new Error("Got nextValueRowId=".concat(u," which is not less than ").concat(e.length));c=e[u]}a.push(c)}if(a.length!==t.length)throw new Error("Invalid row ids.");return a}calculateOutputIndex(t,e,o,n){let s=this.getRowPartitionTensor(t),a=this.getRowPartitionTypeByDimension(t);switch(a){case Le.VALUE_ROWIDS:return this.calculateOutputIndexValueRowID(s,e,o,n);case Le.ROW_SPLITS:if(s.length-1>e.length)throw new Error("Row partition size is greater than output size: ".concat(s.length-1," > ").concat(e.length));return this.calculateOutputIndexRowSplit(s,e,o,n);default:throw new Error("Unsupported partition type: ".concat(Le[a]))}}getFirstDimensionSize(){let t=this.rowPartitionValues[0];if(this.rowPartitionTypes.length===0)throw new Error("No row_partition_types given.");let e=this.rowPartitionTypes[0];switch(e){case Le.FIRST_DIM_SIZE:return t[0];case Le.VALUE_ROWIDS:throw new Error("Cannot handle VALUE_ROWIDS in first dimension.");case Le.ROW_SPLITS:return this.rowPartitionValuesShapes[0][0]-1;default:throw new Error("Cannot handle type ".concat(Le[e]))}}compute(){if(this.rowPartitionValues[0].length<=0)throw new Error("Invalid first partition input. Tensor requires at least one element.");let e=this.getFirstDimensionSize(),o=this.calculateOutputSize(e),n=new Array(this.raggedRank+1);n[n.length-1]=1;for(let p=n.length-2;p>=0;--p)n[p]=n[p+1]*o[p+1];let s=fy(o,!1),a=w.getArrayFromDType(this.valuesDType,w.sizeFromShape(s));if(n[0]*o[0]>0){let p=this.calculateFirstParentOutputIndex(e,n[0],o[0]);for(let c=1;c<=this.raggedRank;++c)p=this.calculateOutputIndex(c-1,p,n[c],o[c]);this.setOutput(this.raggedRank,p,a,s)}return[s,a]}setOutput(t,e,o,n){if(o.length===0)return;let s=this.values,a=o,i=n.slice();i=i.slice(t+1);let p=w.sizeFromShape(i),c=e.length,l=this.defaultValue;if(l.length!==p&&l.length!==1){let h=this.defaultValueShape;ct(()=>{let x=F(l,h);l=Pr(x,i).dataSync()})}let u=0,m=0,f=0;for(let h=0;h<=c;++h){let x=h<c?e[h]:-1;if(x===f){++f;continue}if(m<f){let d=s.subarray(u*p),b=a.subarray(m*p),k=(f-m)*p;my(b,d,k)}if(h>=c){let d=o.length;x=Math.floor(d/p)}if(x>f)if(this.defaultValue.length===1)a.subarray(f*p,x*p).fill(this.defaultValue[0]),f=x;else for(;x>f;){let d=a.slice(f*p);my(d,l,p),++f}x<0?(u=h+1,m=f):(u=h,m=f,f=m+1)}}};function my(r,t,e){for(let o=0;o<e;o++)r[o]=t[o]}function fy(r,t){let e=[];for(let o of r){if(o<0){if(!t)throw new Error("Dimension ".concat(o," must be >= 0"));if(o<-1)throw new Error("Dimension ".concat(o," must be >= -1"));o=-1}e.push(o)}return e}function dy(r,t,e,o,n,s,a,i,p,c){return new Dl(r,t,e,o,n,s,a,i,p,c).compute()}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hy(r,t,e,o){let n=r===t,s=r<t&&e<0,a=t<r&&e>1;if(n||s||a)return w.makeZerosTypedArray(0,o);let i=Math.abs(Math.ceil((t-r)/e)),p=w.makeZerosTypedArray(i,o);t<r&&e===1&&(e=-1),p[0]=r;for(let c=1;c<p.length;c++)p[c]=p[c-1]+e;return p}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var CE=jt(r=>1/Math.sqrt(r)),DE=xe(Hn,CE),gy={kernelName:Hn,backendName:"cpu",kernelFunc:DE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ir(r,t,e,o,n,s,a,i,p,c){let l=[o/n,n],u=r.values,m=t.values;if(o===0)return et(e,t.dtype);let f=p instanceof Nt?p:et(l,t.dtype);typeof p=="string"||typeof p=="number"?f.values.fill(p):typeof p=="boolean"&&f.values.fill(+p);for(let h=0;h<s;h++){let x=[],d=0;for(let b=0;b<a;b++){let k=u[h*a+b];x.push(k),d+=k*i[b]}if(d<0||d>=o/n)throw new Error("Invalid indices: ".concat(x," does not index into ").concat(e));for(let b=0;b<n;b++)c?f.values[d*n+b]+=m[h*n+b]:f.values[d*n+b]=t.rank===0?m[0]:m[h*n+b]}return f}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Kct=jt(r=>1/(1+Math.exp(-r))),Fl=ot(Xn,r=>1/(1+Math.exp(-r))),yy={kernelName:Xn,backendName:"cpu",kernelFunc:Fl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function FE(r,t,e,o,n){let s=Be.isSliceContinous(o,t,e),a=w.sizeFromShape(e),i=w.computeStrides(o);if(s){let u=Be.computeFlatOffset(t,i);return n==="string"?r.slice(u,u+a):r.subarray(u,u+a)}let p=n==="string"?C.fromUint8ToStringArray(r):r,c=et(o,n,p),l=et(e,n);for(let u=0;u<l.size;++u){let m=l.indexToLoc(u),f=m.map((h,x)=>h+t[x]);l.set(c.get(...f),...m)}return n==="string"?C.fromStringArrayToUint8(l.values):l.values}function Ge(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{begin:s,size:a}=o;P(n,"slice");let[i,p]=Be.parseSliceParams(n,s,a);Be.assertParamsValid(n,i,p);let c=e.data.get(n.dataId).values,l=FE(c,i,p,n.shape,n.dtype);return e.makeTensorInfo(p,n.dtype,l)}var xy={kernelName:Ya,backendName:"cpu",kernelFunc:Ge};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function by(r,t,e,o,n,s,a){let i=t[0],p=s[0],c=new Array(p),l=new Array(i),u=t[1];if(p===0){if(i!==0)throw new Error(C.getSparseFillEmptyRowsIndicesDenseShapeMismatch(i));let d=w.getArrayFromDType(e,0),b=w.getArrayFromDType(n,0);return[d,[0,u],b,c,l]}let m=!0,f=0,h=new Array(p).fill(0);for(let d=0;d<i;++d){let b=r[d*u];if(b<0)throw new Error(C.getSparseFillEmptyRowsNegativeIndexErrorMessage(d,b));if(b>=p)throw new Error(C.getSparseFillEmptyRowsOutOfRangeIndexErrorMessage(d,b,p));++h[b],m=m&&b>=f,f=b}let x=!0;for(let d=0;d<p;++d){let b=h[d]===0;c[d]=b,x=x&&!b,h[d]=Math.max(h[d],1),d>0&&(h[d]+=h[d-1])}if(x&&m){let d=r,b=o;for(let k=0;k<i;++k)l[k]=k;return[d,[i,u],b,c,l]}else{let d=h[p-1],b=w.getArrayFromDType(e,d*u),k=w.getArrayFromDType(n,d),I=new Array(p).fill(0);for(let v=0;v<i;++v){let E=r[v*u],A=I[E],$=(E===0?0:h[E-1])+A;I[E]++;for(let D=0;D<u;++D)b[$*u+D]=r[v*u+D];k[$]=o[v],l[v]=$}for(let v=0;v<p;++v)if(I[v]===0){let A=v===0?0:h[v-1];b[A*u+0]=v;for(let $=1;$<u;++$)b[A*u+$]=0;k[A]=a}return[b,[d,u],k,c,l]}}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ny(r,t,e,o,n){let s=w.sizeFromShape(o),a=t[0],i=n.length,p=[],c=1,l=-1;for(let d=0;d<i;++d){let b=n[d];if(b===-1){if(l!==-1)throw new Error(C.getSparseReshapeMultipleNegativeOneOutputDimErrorMessage(l,d));l=d,p.push(1)}else{if(b<0)throw new Error(C.getSparseReshapeNegativeOutputDimErrorMessage(d,b));c*=b,p.push(b)}}if(l!==-1){if(c<=0)throw new Error(C.getSparseReshapeEmptyTensorZeroOutputDimErrorMessage());let d=Math.trunc(s/c);if(c*d!==s)throw new Error(C.getSparseReshapeInputOutputMultipleErrorMessage(o,p));p[l]=d}if(w.sizeFromShape(p)!==s)throw new Error(C.getSparseReshapeInputOutputMismatchErrorMessage(o,p));let m=o.length,f=[];if(m>0){f[m-1]=1;for(let d=m-2;d>=0;--d)f[d]=f[d+1]*o[d+1]}let h=[];if(i>0){h[i-1]=1;for(let d=i-2;d>=0;--d)h[d]=h[d+1]*p[d+1]}let x=w.getArrayFromDType(e,a*i);for(let d=0;d<a;++d){let b=0;for(let k=0;k<m;++k)b+=r[d*m+k]*f[k];for(let k=0;k<i;++k)x[d*i+k]=Math.trunc(b/h[k]),b%=h[k]}return[x,[a,i],p]}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Rp(r,t,e,o,n,s=!1,a=0){let i=o.length,p=[t[0],r.length/t[0]],c=p[1],u=i>0?n[i-1]+1:0;if(u<0)throw new Error(C.getSparseSegmentReductionNegativeSegmentIdsErrorMessage());let m=t.slice();m[0]=u;let f=m.reduce((I,v)=>I*v,1),h=w.getArrayFromDType(e,f);if(i===0)return u>0&&h.fill(a),[h,m];if(u<=0)throw new Error(C.getSparseSegmentReductionNegativeSegmentIdsErrorMessage());let x=0,d=1,b=0,k=n[x];for(;;){let I=0;if(d<i){if(I=n[d],k===I){++d;continue}if(k>=I)throw new Error(C.getSparseSegmentReductionNonIncreasingSegmentIdsErrorMessage())}if(k<0||k>=u)throw new Error(C.getSparseSegmentReductionSegmentIdOutOfRangeErrorMessage(k,u));k>b&&h.fill(a,b*c,k*c);for(let v=x;v<d;++v){let E=o[v];if(E<0||E>=p[0])throw new Error(C.getSparseSegmentReductionIndicesOutOfRangeErrorMessage(v,o[v],p[0]));for(let A=0;A<c;A++)h[k*c+A]+=r[E*c+A]}if(s)for(let v=0;v<c;v++)h[k*c+v]/=d-x;if(x=d,++d,b=k+1,k=I,d>i)break}return b<u&&h.fill(a,b*c,u*c),[h,m]}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ilt=jt(r=>Math.sqrt(r)),_E=ot(Zn,r=>Math.sqrt(r)),wy={kernelName:Zn,backendName:"cpu",kernelFunc:_E};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var OE=mt(((r,t)=>{let e=r-t;return e*e})),RE=xt(Jn,OE),Ty={kernelName:Jn,backendName:"cpu",kernelFunc:RE};/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ME=jt((r,t)=>{let{pattern:e,replaceGlobal:o,rewrite:n}=t;return r.replace(new RegExp(e,o?"g":""),n)}),PE=xe(Qn,ME),Sy={kernelName:Qn,backendName:"cpu",kernelFunc:PE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Iy(r,t,e,o){let n=et(r,t.dtype);for(let s=0;s<n.size;s++){let a=n.indexToLoc(s),i=new Array(a.length);for(let p=0;p<i.length;p++)i[p]=a[p]*e[p]+o[p];n.set(t.get(...i),...a)}return n}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var _l=class{constructor(t,e,o,n,s,a){this.separator=w.encodeString(t),this.nGramWidths=e,this.leftPad=w.encodeString(o),this.rightPad=w.encodeString(n),this.padWidth=s,this.preserveShort=a}getPadWidth(t){return Math.min(this.padWidth<0?t-1:this.padWidth,t-1)}getNumNGrams(t,e){let o=this.getPadWidth(e);return Math.max(0,t+2*o-e+1)}createNGrams(t,e,o,n,s,a){for(let i=0;i<s;++i){let p=this.getPadWidth(a),c=Math.max(0,p-i),l=Math.max(0,p-(s-(i+1))),u=a-(c+l),m=e+(c>0?0:i-p),f=0;f+=c*this.leftPad.length;for(let k=0;k<u;++k)f+=t[m+k].length;f+=l*this.rightPad.length;let h=c+l+u-1;f+=h*this.separator.length,o[n+i]=new Uint8Array(f);let x=o[n+i],d=0,b=k=>k.forEach(I=>x[d++]=I);for(let k=0;k<c;++k)b(this.leftPad),b(this.separator);for(let k=0;k<u-1;++k)b(t[m+k]),b(this.separator);if(u>0){b(t[m+u-1]);for(let k=0;k<l;++k)b(this.separator),b(this.rightPad)}else{for(let k=0;k<l-1;++k)b(this.rightPad),b(this.separator);b(this.rightPad)}}}compute(t,e){let o=t.length,n=e.length;if(n>0){let p=e[0];if(p!==0)throw new Error("First split value must be 0, got ".concat(p));for(let c=1;c<n;++c){let l=e[c]>=p;if(l=l&&e[c]<=o,!l)throw new Error("Invalid split value ".concat(e[c],", must be in [").concat(p,", ").concat(o,"]"));p=e[c]}if(p!==o)throw new Error("Last split value must be data size. Expected ".concat(o,", got ").concat(p))}let s=n-1,a=w.getArrayFromDType("int32",n);if(o===0||n===0){let p=new Array(o);for(let c=0;c<=s;++c)a[c]=0;return[p,a]}a[0]=0;for(let p=1;p<=s;++p){let c=e[p]-e[p-1],l=0;this.nGramWidths.forEach(u=>{l+=this.getNumNGrams(c,u)}),this.preserveShort&&c>0&&l===0&&(l=1),a[p]=a[p-1]+l}let i=new Array(a[s]);for(let p=0;p<s;++p){let c=e[p],l=a[p];if(this.nGramWidths.forEach(u=>{let m=e[p+1]-e[p],f=this.getNumNGrams(m,u);this.createNGrams(t,c,i,l,f,u),l+=f}),this.preserveShort&&l===a[p]){let u=e[p+1]-e[p];if(u===0)continue;let m=u+2*this.padWidth;this.createNGrams(t,c,i,l,1,m)}}return[i,a]}};function ky(r,t,e,o,n,s,a,i){return new _l(e,o,n,s,a,i).compute(r,t)}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function BE(r,t,e,o){if(!r.length)return;if(t.length===0){for(let s=0;s<r.length;++s)o.push(r.subarray(s,s+1));return}if(t.length===1){let s=t[0],a=r.indexOf(s);for(;a!==-1;){let i=r.subarray(0,a);(!e||i.length!==0)&&o.push(i),r=r.subarray(a+1),a=r.indexOf(s)}(!e||r.length!==0)&&o.push(r);return}let n=0;for(let s=0;s<r.length+1;s++)if(s===r.length||t.indexOf(r[s])!==-1){let a=r.subarray(n,s);(!e||a.length!==0)&&o.push(a),n=s+1}}function vy(r,t,e){let o=r.length,n=[],s=0,a=0,i=new Array(o);for(let m=0;m<o;++m){let f=n.length;BE(r[m],t,e,n);let h=n.length-f;i[m]=h,s+=h,a=Math.max(a,h)}let p=w.getArrayFromDType("int32",s*2),c=new Array(s),l=[o,a],u=0;for(let m=0;m<o;++m)for(let f=0;f<i[m];++f)p[u*2]=m,p[u*2+1]=f,c[u]=n[u],++u;return[p,c,l]}/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ey(r,t){let e=w.getArrayFromDType("int32",r.length);for(let o=0;o<r.length;++o)e[o]=w.fingerPrint64(r[o]).modulo(t).getLowBitsUnsigned();return e}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var VE=mt(((r,t)=>r-t)),zE=Jo(((r,t,e,o)=>({real:r-e,imag:t-o}))),Is=xt("Sub",VE,zE),Ay={kernelName:"Sub",backendName:"cpu",kernelFunc:Is};/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $y(r,t){let e=new Array(r.rank);for(let n=0;n<e.length;n++)e[n]=r.shape[n]*t[n];let o=et(e,r.dtype);for(let n=0;n<o.values.length;++n){let s=o.indexToLoc(n),a=new Array(r.rank);for(let p=0;p<a.length;p++)a[p]=s[p]%r.shape[p];let i=r.locToIndex(a);o.values[n]=r.values[i]}return o}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ks=(r,t)=>{let e=t.value-r.value;return e===0?r.index-t.index:e};function Cy(r,t,e=0,o=r.length-1){for(;o>e;){if(o-e>600){let i=o-e+1,p=t-e+1,c=Math.log(i),l=.5*Math.exp(2*c/3),u=.5*Math.sqrt(c*l*(i-l)/i)*Math.sign(p-i/2),m=Math.max(e,Math.floor(t-p*l/i+u)),f=Math.min(o,Math.floor(t+(i-p)*l/i+u));Cy(r,t,m,f)}let n=r[t],s=e,a=o;for(w.swap(r,e,t),ks(r[o],n)>0&&w.swap(r,e,o);s<a;){for(w.swap(r,s,a),s++,a--;ks(r[s],n)<0;)s=s+1;for(;ks(r[a],n)>0;)a=a-1}ks(r[e],n)===0?w.swap(r,e,a):(a=a+1,w.swap(r,a,o)),a<=t&&(e=a+1),t<=a&&(o=a-1)}}function Dy(r,t,e,o,n){let s=t[t.length-1],[a,i]=[r.length/s,s],p=w.getTypedArrayFromDType(e,a*o),c=w.getTypedArrayFromDType("int32",a*o);for(let u=0;u<a;u++){let m=u*i,f=r.subarray(m,m+i),h=new Array(f.length);f.forEach((k,I)=>h[I]={value:k,index:I}),o<h.length&&(Cy(h,o),h=h.slice(0,o)),n&&h.sort(ks);let x=u*o,d=p.subarray(x,x+o),b=c.subarray(x,x+o);for(let k=0;k<o;k++)d[k]=h[k].value,b[k]=h[k].index}let l=t.slice();return l[l.length-1]=o,[et(l,e,p),et(l,"int32",c)]}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Fy(r,t,e,o){let n=w.parseAxisParam(t,e)[0],s=[1,e[0],1];for(let h=0;h<n;h++)s[0]*=e[h];s[1]=e[n];for(let h=n+1;h<e.length;h++)s[2]*=e[h];let a=new Map,i=new Int32Array(e[n]),p=new Nt(s,o,r),c=[],l=s[0]===1&&s[2]===1;for(let h=0;h<e[n];h++){let x;if(l)x=r[h].toString();else{let b=[];for(let k=0;k<s[0];k++)for(let I=0;I<s[2];I++)b.push(p.get(k,h,I));x=b.join(",")}let d=a.get(x);if(d!=null)i[h]=d;else{let b=a.size;a.set(x,b),i[h]=b,c.push(h)}}let u=s.slice();u[1]=a.size;let m=new Nt(u,o);c.forEach((h,x)=>{for(let d=0;d<s[0];d++)for(let b=0;b<s[2];b++)m.set(p.get(d,h,b),d,x,b)});let f=e.slice();return f[n]=u[1],{outputValues:m.values,outputShape:f,indices:i}}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */mm("cpu",()=>new Ss,1);/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Ol=ot("Elu",r=>r>=0?r:Math.exp(r)-1),_y={kernelName:"Elu",backendName:"cpu",kernelFunc:Ol};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Rl(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{alpha:s}=o;P([n],"leakyRelu");let a=w.sizeFromShape(n.shape),i=e.data.get(n.dataId).values,p=w.getTypedArrayFromDType("float32",a);for(let c=0;c<i.length;c++)p[c]=i[c]<0?s*i[c]:i[c];return e.makeTensorInfo(n.shape,"float32",p)}var Oy={kernelName:Na,backendName:"cpu",kernelFunc:Rl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var LE=mt((r,t)=>r<0?t*r:r);function Ml(r){let{inputs:t,backend:e}=r,{x:o,alpha:n}=t;P([o,n],"prelu");let s=e.data.get(o.dataId).values,a=e.data.get(n.dataId).values,[i,p]=LE(o.shape,n.shape,s,a,"float32");return e.makeTensorInfo(p,"float32",i)}var Ry={kernelName:Ra,backendName:"cpu",kernelFunc:Ml};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Pl=ot(Gn,r=>Math.max(0,r)),My={kernelName:Gn,backendName:"cpu",kernelFunc:Pl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Bl=ot(Wn,r=>Math.min(Math.max(0,r),6)),Py={kernelName:Wn,backendName:"cpu",kernelFunc:Bl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function To(r,t,e,o,n){if(e==="linear")return oe({inputs:{x:t},backend:r});if(e==="relu")return Pl({inputs:{x:t},backend:r});if(e==="elu")return Ol({inputs:{x:t},backend:r});if(e==="relu6")return Bl({inputs:{x:t},backend:r});if(e==="prelu")return Ml({inputs:{x:t,alpha:o},backend:r});if(e==="leakyrelu")return Rl({inputs:{x:t},backend:r,attrs:{alpha:n}});if(e==="sigmoid")return Fl({inputs:{x:t},backend:r});throw new Error("Activation ".concat(e," has not been implemented for the CPU backend."))}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ft(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{shape:s}=o,a=w.sizeFromShape(n.shape),i=w.inferFromImplicitShape(s,a),p=w.sizeFromShape(i);w.assert(a===p,()=>"The new shape (".concat(i,") has ").concat(p," elements and the old ")+"shape (".concat(n.shape,") has ").concat(a," elements. The new shape and old ")+"shape must have the same number of elements."),e.incRef(n.dataId);let c=e.data.get(n.dataId);if(c.complexTensorInfos!=null){let l=c.complexTensorInfos.real,u=c.complexTensorInfos.imag;l.shape=i,u.shape=i}return{dataId:n.dataId,shape:i,dtype:n.dtype}}var By={kernelName:Ga,backendName:"cpu",kernelFunc:ft};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Vl(r){let{inputs:t,backend:e,attrs:o}=r,{a:n,b:s}=t,{transposeA:a,transposeB:i}=o;P([n,s],"matMul");let p=n.shape.length,c=s.shape.length,l=a?n.shape[p-2]:n.shape[p-1],u=i?s.shape[c-1]:s.shape[c-2],m=a?n.shape[p-1]:n.shape[p-2],f=i?s.shape[c-2]:s.shape[c-1],h=n.shape.slice(0,-2),x=s.shape.slice(0,-2),d=w.sizeFromShape(h),b=w.sizeFromShape(x),I=Vr.assertAndGetBroadcastShape(n.shape.slice(0,-2),s.shape.slice(0,-2)).concat([m,f]);w.assert(l===u,()=>"Error in matMul: inner shapes (".concat(l,") and (")+"".concat(u,") of Tensors with shapes ").concat(n.shape," and ")+"".concat(s.shape," and transposeA=").concat(a)+" and transposeB=".concat(i," must match."));let v=a?[d,l,m]:[d,m,l],E=i?[b,f,u]:[b,u,f],A=ft({inputs:{x:n},backend:e,attrs:{shape:v}}),$=ft({inputs:{x:s},backend:e,attrs:{shape:E}}),D=a?A.shape[1]:A.shape[2],_=a?A.shape[2]:A.shape[1],O=i?$.shape[1]:$.shape[2],R=Math.max(d,b),z=e.data.get(A.dataId).values,M=e.data.get($.dataId).values,V=w.computeStrides(A.shape),B=w.computeStrides($.shape),[L,q,G]=a?[V[0],1,V[1]]:[V[0],V[1],1],[W,U,K]=i?[1,B[1],B[0]]:[B[1],1,B[0]],Z=_*O,j=et([R,_,O],A.dtype),J=j.values,X=e.blockSize;for(let tt=0;tt<R;tt++){let nt=tt%d,pt=tt%b;for(let it=0;it<_;it+=X){let dt=Math.min(it+X,_);for(let ht=0;ht<O;ht+=X){let kt=Math.min(ht+X,O);for(let $t=0;$t<D;$t+=X){let Gt=Math.min($t+X,D);for(let Ct=it;Ct<dt;Ct++)for(let vt=ht;vt<kt;vt++){let Vt=0;for(let Mt=$t;Mt<Gt;Mt++){let mr=z[nt*L+Ct*q+Mt*G],Qt=M[Mt*W+vt*U+pt*K];Vt+=mr*Qt}J[tt*Z+(Ct*O+vt)]+=Vt}}}}}return e.disposeIntermediateTensorInfo(A),e.disposeIntermediateTensorInfo($),e.makeTensorInfo(I,j.dtype,j.values)}var Vy={kernelName:Ws,backendName:"cpu",kernelFunc:Vl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function GE(r){let{inputs:t,backend:e,attrs:o}=r,{a:n,b:s,bias:a,preluActivationWeights:i}=t,{transposeA:p,transposeB:c,activation:l,leakyreluAlpha:u}=o,m,f,h,x=[];m=Vl({inputs:{a:n,b:s},attrs:{transposeA:p,transposeB:c},backend:e}),a&&(f=lr({inputs:{a:m,b:a},backend:e}),x.push(m),m=f),l&&(h=To(e,m,l,i,u),x.push(m),m=h);for(let b of x)e.disposeIntermediateTensorInfo(b);return m}var zy={kernelName:rs,backendName:"cpu",kernelFunc:GE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var WE=ot(ln,r=>Math.acos(r)),Ly={kernelName:ln,backendName:"cpu",kernelFunc:WE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var qE=ot(un,r=>Math.acosh(r)),Gy={kernelName:un,backendName:"cpu",kernelFunc:qE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function HE(r){let{inputs:t,backend:e}=r,o=t;P(t,"addN");let n=o.map(i=>e.data.get(i.dataId).values),s=et(o[0].shape,o[0].dtype),a=s.values;for(let i=0;i<o.length;i++){let p=n[i];for(let c=0;c<a.length;c++)a[c]+=p[c]}return e.makeTensorInfo(s.shape,s.dtype,s.values)}var Wy={kernelName:Bs,backendName:"cpu",kernelFunc:HE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function UE(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o;P(n,"all");let i=w.parseAxisParam(s,n.shape),p=i,c=C.getAxesPermutation(p,n.shape.length),l=n;c!=null&&(l=_t({inputs:{x:n},backend:e,attrs:{perm:c}}),p=C.getInnerMostAxes(p.length,n.shape.length)),C.assertAxesAreInnerMostDims("all",p,l.shape.length);let[u,m]=C.computeOutAndReduceShapes(l.shape,p),f=w.sizeFromShape(m),h=w.makeZerosTypedArray(w.sizeFromShape(u),l.dtype),x=e.data.get(l.dataId).values;for(let b=0;b<h.length;++b){let k=b*f,I=x[k];for(let v=0;v<f;++v){let E=x[k+v];I=I&&E}h[b]=I}c!=null&&e.disposeIntermediateTensorInfo(l);let d=e.makeTensorInfo(u,l.dtype,h);if(a){let b=C.expandShapeToKeepDim(u,i),k=ft({inputs:{x:d},backend:e,attrs:{shape:b}});return e.disposeIntermediateTensorInfo(d),k}return d}var qy={kernelName:"All",backendName:"cpu",kernelFunc:UE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function KE(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o;P(n,"any");let i=w.parseAxisParam(s,n.shape),p=i,c=C.getAxesPermutation(p,n.shape.length),l=n;c!=null&&(l=_t({inputs:{x:n},backend:e,attrs:{perm:c}}),p=C.getInnerMostAxes(p.length,n.shape.length)),C.assertAxesAreInnerMostDims("any",p,l.shape.length);let[u,m]=C.computeOutAndReduceShapes(l.shape,p),f=w.sizeFromShape(m),h=w.makeZerosTypedArray(w.sizeFromShape(u),l.dtype),x=e.data.get(l.dataId).values;for(let b=0;b<h.length;++b){let k=b*f,I=x[k];for(let v=0;v<f;++v){let E=x[k+v];I=I||E}h[b]=I}c!=null&&e.disposeIntermediateTensorInfo(l);let d=e.makeTensorInfo(u,l.dtype,h);if(a){let b=C.expandShapeToKeepDim(u,i),k=ft({inputs:{x:d},backend:e,attrs:{shape:b}});return e.disposeIntermediateTensorInfo(d),k}return d}var Hy={kernelName:"Any",backendName:"cpu",kernelFunc:KE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function jE(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s}=o;P(n,"argMax");let a=w.parseAxisParam(s,n.shape),i=C.getAxesPermutation(a,n.shape.length),p=n,c=[];i!=null&&(p=_t({inputs:{x:n},backend:e,attrs:{perm:i}}),c.push(p),a=C.getInnerMostAxes(a.length,p.shape.length)),a=[a[0]],C.assertAxesAreInnerMostDims("argMax",a,p.shape.length);let[l,u]=C.computeOutAndReduceShapes(p.shape,a),m=w.sizeFromShape(l),f=w.makeZerosTypedArray(m,"int32"),h=w.sizeFromShape(u),x=e.data.get(p.dataId).values;for(let d=0;d<f.length;++d){let b=d*h,k=x[b],I=0;for(let v=0;v<h;++v){let E=x[b+v];E>k&&(k=E,I=v)}f[d]=I}return c.forEach(d=>e.disposeIntermediateTensorInfo(d)),e.makeTensorInfo(l,"int32",f)}var Uy={kernelName:Vs,backendName:"cpu",kernelFunc:jE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function XE(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s}=o;P(n,"argMin");let a=w.parseAxisParam(s,n.shape),i=C.getAxesPermutation(a,n.shape.length),p=n,c=[];i!=null&&(p=_t({inputs:{x:n},backend:e,attrs:{perm:i}}),c.push(p),a=C.getInnerMostAxes(a.length,p.shape.length)),a=[a[0]],C.assertAxesAreInnerMostDims("argMin",a,p.shape.length);let[l,u]=C.computeOutAndReduceShapes(p.shape,a),m=w.sizeFromShape(l),f=w.makeZerosTypedArray(m,"int32"),h=w.sizeFromShape(u),x=e.data.get(p.dataId).values;for(let d=0;d<f.length;++d){let b=d*h,k=x[b],I=0;for(let v=0;v<h;++v){let E=x[b+v];E<k&&(k=E,I=v)}f[d]=I}return c.forEach(d=>e.disposeIntermediateTensorInfo(d)),e.makeTensorInfo(l,"int32",f)}var Ky={kernelName:zs,backendName:"cpu",kernelFunc:XE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var YE=ot(mn,r=>Math.asin(r)),jy={kernelName:mn,backendName:"cpu",kernelFunc:YE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ZE=ot(fn,r=>Math.asinh(r)),Xy={kernelName:fn,backendName:"cpu",kernelFunc:ZE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var JE=ot(dn,r=>Math.atan(r)),Yy={kernelName:dn,backendName:"cpu",kernelFunc:JE};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var QE=mt((r,t)=>Math.atan2(r,t)),t2=xt(gn,QE),Zy={kernelName:gn,backendName:"cpu",kernelFunc:t2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var e2=ot(hn,r=>Math.atanh(r)),Jy={kernelName:hn,backendName:"cpu",kernelFunc:e2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Qo(r,t,e,o,n,s){let a=n.strideHeight,i=n.strideWidth,p=n.dilationHeight,c=n.dilationWidth,l=n.effectiveFilterHeight,u=n.effectiveFilterWidth,m=n.padInfo.top,f=n.padInfo.left,h=s==="max"?Number.NEGATIVE_INFINITY:Number.POSITIVE_INFINITY,x=et(n.outShape,e),d=x.values,b=n.outShape[1]*n.outShape[2]*n.outShape[3],k=n.outShape[2]*n.outShape[3],I=n.outShape[3];for(let v=0;v<n.batchSize;++v){let E=v*b,A=v*o[0];for(let $=0;$<n.inChannels;++$)for(let D=0;D<n.outHeight;++D){let _=D*a-m,O=Math.max(0,_),R=Math.min(n.inHeight,l+_),z=E+D*k;for(let M=0;M<n.outWidth;++M){let V=M*i-f,B=Math.max(0,V),L=Math.min(n.inWidth,u+V),q=h,G=0,W=0;for(let K=O;K<R;K+=p){let Z=A+K*o[1];for(let j=B;j<L;j+=c){let J=Z+j*o[2],X=r[J+$];s==="max"&&X>q?q=X:s==="avg"&&(G+=X,W++)}if(isNaN(q))break}let U=z+M*I+$;d[U]=s==="avg"?G/W:q}}}return x}function Mp(r,t,e,o,n=!1,s=!1){let a=et(o.outShape,"int32"),i=o.strideHeight,p=o.strideWidth,c=o.dilationHeight,l=o.dilationWidth,u=o.effectiveFilterHeight,m=o.effectiveFilterWidth,f=o.padInfo.top,h=o.padInfo.left,x=et(t,e,r);for(let d=0;d<o.batchSize;++d)for(let b=0;b<o.inChannels;++b)for(let k=0;k<o.outHeight;++k){let I=k*i-f,v=I;for(;v<0;)v+=c;let E=Math.min(o.inHeight,u+I);for(let A=0;A<o.outWidth;++A){let $=A*p-h,D=$;for(;D<0;)D+=l;let _=Math.min(o.inWidth,m+$),O=Number.NEGATIVE_INFINITY,R=-1;for(let z=v;z<E;z+=c){let M=z-I;for(let V=D;V<_;V+=l){let B=V-$,L=x.get(d,z,V,b);L>O&&(O=L,n?R=s?((d*o.inHeight+z)*o.inWidth+V)*o.inChannels+b:(z*o.inWidth+V)*o.inChannels+b:R=M*m+B)}}a.set(R,d,k,A,b)}}return a}function Pp(r,t,e,o,n,s){let a=n.strideDepth,i=n.strideHeight,p=n.strideWidth,c=n.dilationDepth,l=n.dilationHeight,u=n.dilationWidth,m=n.effectiveFilterDepth,f=n.effectiveFilterHeight,h=n.effectiveFilterWidth,x=n.padInfo.front,d=n.padInfo.top,b=n.padInfo.left,k=s==="max"?Number.NEGATIVE_INFINITY:Number.POSITIVE_INFINITY,I=et(n.outShape,e),v=I.values,E=n.outShape[1]*n.outShape[2]*n.outShape[3]*n.outShape[4],A=n.outShape[2]*n.outShape[3]*n.outShape[4],$=n.outShape[3]*n.outShape[4],D=n.outShape[4];for(let _=0;_<n.batchSize;++_){let O=_*E,R=_*o[0];for(let z=0;z<n.inChannels;++z)for(let M=0;M<n.outDepth;++M){let V=M*a-x,B=V;for(;B<0;)B+=c;let L=Math.min(n.inDepth,m+V),q=O+M*A;for(let G=0;G<n.outHeight;++G){let W=G*i-d,U=W;for(;U<0;)U+=l;let K=Math.min(n.inHeight,f+W),Z=q+G*$;for(let j=0;j<n.outWidth;++j){let J=j*p-b,X=J;for(;X<0;)X+=u;let tt=Math.min(n.inWidth,h+J),nt=Z+j*D,pt=k,it=0,dt=0;for(let kt=B;kt<L;kt+=c){let $t=R+kt*o[1];for(let Gt=U;Gt<K;Gt+=l){let Ct=$t+Gt*o[2];for(let vt=X;vt<tt;vt+=u){let Vt=Ct+vt*o[3],Mt=r[Vt+z];if(s==="max"&&Mt>pt?pt=Mt:s==="avg"&&(it+=Mt,dt++),isNaN(pt))break}if(isNaN(pt))break}if(isNaN(pt))break}let ht=nt+z;v[ht]=s==="avg"?it/Math.max(dt,1):pt}}}}return I}function Qy(r,t){let e=et(t.outShape,"int32"),o=t.strideDepth,n=t.strideHeight,s=t.strideWidth,a=t.dilationDepth,i=t.dilationHeight,p=t.dilationWidth,c=t.effectiveFilterDepth,l=t.effectiveFilterHeight,u=t.effectiveFilterWidth,m=t.padInfo.front,f=t.padInfo.top,h=t.padInfo.left;for(let x=0;x<t.batchSize;++x)for(let d=0;d<t.inChannels;++d)for(let b=0;b<t.outDepth;++b){let k=b*o-m,I=k;for(;I<0;)I+=a;let v=Math.min(t.inDepth,c+k);for(let E=0;E<t.outHeight;++E){let A=E*n-f,$=A;for(;$<0;)$+=i;let D=Math.min(t.inHeight,l+A);for(let _=0;_<t.outWidth;++_){let O=_*s-h,R=O;for(;R<0;)R+=p;let z=Math.min(t.inWidth,u+O),M=Number.NEGATIVE_INFINITY,V=-1;for(let B=I;B<v;B+=a){let L=B-k;for(let q=$;q<D;q+=i){let G=q-A;for(let W=R;W<z;W+=p){let U=W-O,K=r.get(x,B,q,W,d);K>=M&&(M=K,V=L*l*u+G*l+U)}}}e.set(V,x,b,E,_,d)}}}return e}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function r2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t;P(n,"avgPool");let{filterSize:s,strides:a,pad:i,dimRoundingMode:p}=o,c=1;w.assert(C.eitherStridesOrDilationsAreOne(a,c),()=>"Error in avgPool: Either strides or dilations must be 1. "+"Got strides ".concat(a," and dilations '").concat(c,"'"));let l=C.computePool2DInfo(n.shape,s,a,c,i,p),u;if(l.filterWidth===1&&l.filterHeight===1&&w.arraysEqual(l.inShape,l.outShape))u=oe({inputs:{x:n},backend:e});else{let m=e.data.get(n.dataId).values,f=w.computeStrides(n.shape),h=Qo(m,n.shape,n.dtype,f,l,"avg");u=e.makeTensorInfo(l.outShape,n.dtype,h.values)}return u}var tx={kernelName:Ls,backendName:"cpu",kernelFunc:r2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function o2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{filterSize:s,strides:a,pad:i,dimRoundingMode:p,dataFormat:c}=o;P(n,"avgPool3d");let l=C.computePool3DInfo(n.shape,s,a,1,i,p,c),u=e.data.get(n.dataId).values,m=Pp(u,n.shape,n.dtype,w.computeStrides(n.shape),l,"avg");return e.makeTensorInfo(m.shape,"float32",m.values)}var ex={kernelName:Gs,backendName:"cpu",kernelFunc:o2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function n2(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,input:s}=t,{filterSize:a,strides:i,pad:p,dimRoundingMode:c}=o;P([n,s],"avgPool3DGrad");let l=C.computePool3DInfo(s.shape,a,i,1,p,c),u=l.strideDepth,m=l.strideHeight,f=l.strideWidth,h=l.filterDepth,x=l.filterHeight,d=l.filterWidth,b=l.dilationDepth,k=l.dilationHeight,I=l.dilationWidth,v=l.effectiveFilterDepth,E=l.effectiveFilterHeight,A=l.effectiveFilterWidth,$=v-1-l.padInfo.front,D=A-1-l.padInfo.left,_=E-1-l.padInfo.top,O=et(s.shape,"float32"),R=1/(h*x*d),z=e.bufferSync(n);for(let M=0;M<l.batchSize;++M)for(let V=0;V<l.inChannels;++V)for(let B=0;B<l.inDepth;++B)for(let L=0;L<l.inHeight;++L)for(let q=0;q<l.inWidth;++q){let G=B-$,W=L-_,U=q-D,K=0;for(let Z=0;Z<v;Z+=b){let j=(G+Z)/u;if(!(j<0||j>=l.outDepth||Math.floor(j)!==j))for(let J=0;J<E;J+=k){let X=(W+J)/m;if(!(X<0||X>=l.outHeight||Math.floor(X)!==X))for(let tt=0;tt<A;tt+=I){let nt=(U+tt)/f;if(nt<0||nt>=l.outWidth||Math.floor(nt)!==nt)continue;let pt=z.get(M,j,X,nt,V);K+=pt}}}O.set(K*R,M,B,L,q,V)}return e.makeTensorInfo(O.shape,O.dtype,O.values)}var rx={kernelName:Iu,backendName:"cpu",kernelFunc:n2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function s2(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,input:s}=t,a=s;P([n,s],"avgPoolGrad");let{filterSize:i,strides:p,pad:c}=o,l=C.computePool2DInfo(a.shape,i,p,1,c),u=l.strideHeight,m=l.strideWidth,f=l.filterHeight,h=l.filterWidth,x=l.dilationHeight,d=l.dilationWidth,b=l.effectiveFilterHeight,k=l.effectiveFilterWidth,I=k-1-l.padInfo.left,v=b-1-l.padInfo.top,E=et(a.shape,"float32"),A=1/(f*h),$=e.data.get(n.dataId).values,D=et(n.shape,"float32",$);for(let _=0;_<l.batchSize;++_)for(let O=0;O<l.inChannels;++O)for(let R=0;R<l.inHeight;++R)for(let z=0;z<l.inWidth;++z){let M=R-v,V=z-I,B=0;for(let L=0;L<b;L+=x){let q=(M+L)/u;if(!(q<0||q>=l.outHeight||Math.floor(q)!==q))for(let G=0;G<k;G+=d){let W=(V+G)/m;if(W<0||W>=l.outWidth||Math.floor(W)!==W)continue;let U=D.get(_,q,W,O);B+=U}}E.set(B*A,_,R,z,O)}return e.makeTensorInfo(E.shape,E.dtype,E.values)}var ox={kernelName:Su,backendName:"cpu",kernelFunc:s2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function a2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,scale:s,offset:a,mean:i,variance:p}=t;w.assert(i.shape.length===p.shape.length,()=>"Batch normalization gradient requires mean and variance to have equal ranks."),w.assert(a==null||i.shape.length===a.shape.length,()=>"Batch normalization gradient requires mean and offset to have equal ranks."),w.assert(s==null||i.shape.length===s.shape.length,()=>"Batch normalization gradient requires mean and scale to have equal ranks."),P([n,i,p,s,a],"batchNorm");let{varianceEpsilon:c}=o;c==null&&(c=.001);let l=e.data.get(n.dataId).values,u=e.data.get(i.dataId).values,m=e.data.get(p.dataId).values,f=s?e.data.get(s.dataId).values:new Float32Array([1]),h=a?e.data.get(a.dataId).values:new Float32Array([0]),x=new Float32Array(l.length),d=h.length,b=f.length,k=m.length,I=u.length,v=0,E=0,A=0,$=0;for(let D=0;D<l.length;++D)x[D]=h[v++]+(l[D]-u[E++])*f[A++]/Math.sqrt(m[$++]+c),v>=d&&(v=0),E>=I&&(E=0),A>=b&&(A=0),$>=k&&($=0);return e.makeTensorInfo(n.shape,n.dtype,x)}var nx={kernelName:ha,backendName:"cpu",kernelFunc:a2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function i2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{blockShape:s,crops:a}=o;P([n],"batchToSpaceND");let i=s.reduce((b,k)=>b*k),p=C.getReshaped(n.shape,s,i),c=C.getPermuted(p.length,s.length),l=C.getReshapedPermuted(n.shape,s,i),u=C.getSliceBeginCoords(a,s.length),m=C.getSliceSize(l,a,s.length),f=ft({inputs:{x:n},backend:e,attrs:{shape:p}}),h=_t({inputs:{x:f},backend:e,attrs:{perm:c}}),x=ft({inputs:{x:h},backend:e,attrs:{shape:l}}),d=Ge({inputs:{x},backend:e,attrs:{begin:u,size:m}});return e.disposeIntermediateTensorInfo(f),e.disposeIntermediateTensorInfo(h),e.disposeIntermediateTensorInfo(x),d}var sx={kernelName:qs,backendName:"cpu",kernelFunc:i2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function p2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,weights:s}=t,{size:a}=o,i=e.data.get(n.dataId).values,p=e.data.get(s.dataId).values,c=_p(i,p,s.dtype,s.shape,a);return e.makeTensorInfo([a],s.dtype,c)}var ax={kernelName:Hs,backendName:"cpu",kernelFunc:p2};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function c2(r){let{inputs:t,backend:e}=r,{s0:o,s1:n}=t,s=e.data.get(o.dataId).values,a=e.data.get(n.dataId).values,i=C.assertAndGetBroadcastShape(Array.from(s),Array.from(a));return e.makeTensorInfo([i.length],"int32",Int32Array.from(i))}var ix={kernelName:Us,backendName:"cpu",kernelFunc:c2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var l2=ot(bn,(r,t)=>{let e=t;return r>e.clipValueMax?e.clipValueMax:r<e.clipValueMin?e.clipValueMin:r}),px={kernelName:bn,backendName:"cpu",kernelFunc:l2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var u2=r=>{let{x:t}=r.inputs,e=r.backend,o=new Float32Array(w.sizeFromShape(t.shape)),n=e.data.get(t.dataId),s=n.complexTensorInfos.real,a=n.complexTensorInfos.imag,i=e.data.get(s.dataId).values,p=e.data.get(a.dataId).values;for(let c=0;c<i.length;c++){let l=i[c],u=p[c];o[c]=Math.hypot(l,u)}return e.makeOutput(o,t.shape,"float32")},cx={kernelName:js,backendName:"cpu",kernelFunc:u2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ur(r){let{inputs:t,backend:e}=r,{input:o}=t,n=e.data.get(o.dataId).complexTensorInfos.imag,s=e.data.get(n.dataId).values;return e.makeTensorInfo(n.shape,n.dtype,s)}var lx={kernelName:ba,backendName:"cpu",kernelFunc:ur};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ur(r){let{inputs:t,backend:e,attrs:o}=r,{axis:n}=o,s=w.parseAxisParam(n,t[0].shape)[0],a=t.map(x=>x.shape);C.assertParamsConsistent(a,s);let i=C.computeOutShape(t.map(x=>x.shape),s);if(w.sizeFromShape(i)===0)return e.makeTensorInfo(i,t[0].dtype,[]);let p=t.filter(x=>w.sizeFromShape(x.shape)>0);if(p.length===1)return oe({inputs:{x:p[0]},backend:e});if(p[0].dtype==="complex64"){let x=p.map(v=>Ve({inputs:{input:v},backend:e})),d=p.map(v=>ur({inputs:{input:v},backend:e})),b=Ur({inputs:x,backend:e,attrs:{axis:s}}),k=Ur({inputs:d,backend:e,attrs:{axis:s}}),I=Ut({inputs:{real:b,imag:k},backend:e});return x.forEach(v=>e.disposeIntermediateTensorInfo(v)),d.forEach(v=>e.disposeIntermediateTensorInfo(v)),e.disposeIntermediateTensorInfo(b),e.disposeIntermediateTensorInfo(k),I}let c=p.map(x=>{let b=[-1,w.sizeFromShape(x.shape.slice(s))];return ft({inputs:{x},backend:e,attrs:{shape:b}})}),l=c.map(x=>({vals:e.data.get(x.dataId).values,shape:x.shape}));i=C.computeOutShape(c.map(x=>x.shape),1);let u=c[0].shape[0]===1,m=zg(l,i,t[0].dtype,u),f=C.computeOutShape(p.map(x=>x.shape),s),h=e.makeTensorInfo(f,t[0].dtype,m);return c.forEach(x=>e.disposeIntermediateTensorInfo(x)),h}var ux={kernelName:Xs,backendName:"cpu",kernelFunc:Ur};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zl(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,filter:s}=t,{strides:a,pad:i,dataFormat:p,dilations:c,dimRoundingMode:l}=o;P([n,s],"conv2d");let u=C.convertConv2DDataFormat(p),m=C.computeConv2DInfo(n.shape,s.shape,a,c,i,l,!1,u),f=m.filterHeight,h=m.filterWidth,x=m.dilationHeight,d=m.dilationWidth,b=m.padInfo.left,k=m.padInfo.top,I=m.dataFormat==="channelsLast",v=new Nt(m.outShape,n.dtype),E=w.computeStrides(n.shape),A=w.computeStrides(s.shape),$=E[0],D=I?E[1]:E[2],_=I?E[2]:1,O=I?1:E[1],R=v.strides[0],z=I?v.strides[1]:v.strides[2],M=I?v.strides[2]:1,V=I?1:v.strides[1],B=e.data.get(n.dataId).values,L=e.data.get(s.dataId).values,q=v.values;for(let G=0;G<m.batchSize;++G){let W=G*$,U=G*R;for(let K=0;K<m.outHeight;++K){let Z=U+K*z,j=K*m.strideHeight-k;for(let J=0;J<f;++J){let X=j+J*x;if(X<0||X>=m.inHeight)continue;let tt=J*A[0],nt=W+X*D;for(let pt=0;pt<m.outWidth;++pt){let it=Z+pt*M,dt=pt*m.strideWidth-b;for(let ht=0;ht<h;++ht){let kt=dt+ht*d;if(kt<0||kt>=m.inWidth)continue;let $t=tt+ht*A[1],Gt=nt+kt*_,Ct=$t;for(let vt=0;vt<m.inChannels;++vt){let Vt=B[Gt+vt*O];for(let Mt=0;Mt<m.outChannels;++Mt)q[it+Mt*V]+=Vt*L[Ct+Mt];Ct+=m.outChannels}}}}}}return e.makeTensorInfo(v.shape,v.dtype,q)}var mx={kernelName:Ys,backendName:"cpu",kernelFunc:zl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function m2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,dy:s}=t,{strides:a,pad:i,dataFormat:p,dimRoundingMode:c,filterShape:l}=o;P([n,s],"conv2dBackpropFilter");let u=C.convertConv2DDataFormat(p),m=C.computeConv2DInfo(n.shape,l,a,1,i,c,!1,u),{strideHeight:f,strideWidth:h,filterHeight:x,filterWidth:d}=m,b=m.dataFormat==="channelsLast",k=new Nt(m.filterShape,"float32"),I=m.padInfo.left,v=m.padInfo.top,E=e.data.get(n.dataId).values,A=e.data.get(s.dataId).values,$=new Nt(n.shape,n.dtype,E),D=new Nt(s.shape,s.dtype,A);for(let _=0;_<x;++_){let O=Math.max(0,Math.ceil((v-_)/f)),R=Math.min(m.outHeight,(m.inHeight+v-_)/f);for(let z=0;z<d;++z){let M=Math.max(0,Math.ceil((I-z)/h)),V=Math.min(m.outWidth,(m.inWidth+I-z)/h);for(let B=0;B<m.inChannels;++B)for(let L=0;L<m.outChannels;++L){let q=0;for(let G=0;G<m.batchSize;++G)for(let W=O;W<R;++W){let U=_+W*f-v;for(let K=M;K<V;++K){let Z=z+K*h-I;b?q+=$.get(G,U,Z,B)*D.get(G,W,K,L):q+=$.get(G,B,U,Z)*D.get(G,L,W,K)}}k.set(q,_,z,B,L)}}}return e.makeTensorInfo(k.shape,k.dtype,k.values)}var fx={kernelName:Zs,backendName:"cpu",kernelFunc:m2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function f2(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,filter:s}=t,{inputShape:a,strides:i,pad:p,dataFormat:c,dimRoundingMode:l}=o;P([n,s],"conv2dBackpropInput");let u=w.computeStrides(s.shape),m=w.computeStrides(n.shape),f=C.convertConv2DDataFormat(c),h=C.computeConv2DInfo(a,s.shape,i,1,p,l,!1,f),x=new Nt(h.inShape,"float32"),d=x.values,b=e.data.get(n.dataId).values,k=e.data.get(s.dataId).values,[I,v,E]=u,{batchSize:A,filterHeight:$,filterWidth:D,inChannels:_,inHeight:O,inWidth:R,outChannels:z,outHeight:M,outWidth:V,strideHeight:B,strideWidth:L}=h;f=h.dataFormat;let q=$-1-h.padInfo.top,G=D-1-h.padInfo.left,W=f==="channelsLast",U=x.strides[0],K=W?x.strides[1]:x.strides[2],Z=W?x.strides[2]:1,j=W?1:x.strides[1],J=m[0],X=W?m[1]:m[2],tt=W?m[2]:1,nt=W?1:m[1];for(let pt=0;pt<A;++pt)for(let it=0;it<_;++it)for(let dt=0;dt<O;++dt){let ht=dt-q,kt=Math.max(0,Math.ceil(ht/B)),$t=Math.min(M,($+ht)/B);for(let Gt=0;Gt<R;++Gt){let Ct=Gt-G,vt=Math.max(0,Math.ceil(Ct/L)),Vt=Math.min(V,(D+Ct)/L),Mt=0;for(let Qt=kt;Qt<$t;++Qt){let vr=Qt*B-ht;for(let ve=vt;ve<Vt;++ve){let jr=ve*L-Ct,We=J*pt+X*Qt+tt*ve,fr=I*($-1-vr)+v*(D-1-jr)+E*it;for(let Er=0;Er<z;++Er){let Ar=b[We+nt*Er],$r=k[fr+Er];Mt+=Ar*$r}}}let mr=U*pt+K*dt+Z*Gt+j*it;d[mr]=Mt}}return e.makeTensorInfo(x.shape,x.dtype,x.values)}var dx={kernelName:Js,backendName:"cpu",kernelFunc:f2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function d2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,filter:s}=t,{strides:a,pad:i,dilations:p}=o;P([n,s],"conv3d");let c=C.computeConv3DInfo(n.shape,s.shape,a,p,i),{filterDepth:l,filterHeight:u,filterWidth:m,dilationDepth:f,dilationHeight:h,dilationWidth:x,padInfo:d}=c,b=d.front,k=d.left,I=d.top,v=new Nt(c.outShape,n.dtype),E=e.data.get(n.dataId).values,A=e.data.get(s.dataId).values,$=v.values,D=w.computeStrides(n.shape),_=w.computeStrides(s.shape);for(let O=0;O<c.batchSize;++O){let R=O*D[0],z=O*v.strides[0];for(let M=0;M<c.outDepth;++M){let V=z+M*v.strides[1],B=M*c.strideDepth-b;for(let L=0;L<l;++L){let q=B+L*f;if(q<0||q>=c.inDepth)continue;let G=L*_[0],W=R+q*D[1];for(let U=0;U<c.outHeight;++U){let K=V+U*v.strides[2],Z=U*c.strideHeight-I;for(let j=0;j<u;++j){let J=Z+j*h;if(J<0||J>=c.inHeight)continue;let X=G+j*_[1],tt=W+J*D[2];for(let nt=0;nt<c.outWidth;++nt){let pt=K+nt*c.outChannels,it=nt*c.strideWidth-k;for(let dt=0;dt<m;++dt){let ht=it+dt*x;if(ht<0||ht>=c.inWidth)continue;let kt=X+dt*_[2],$t=tt+ht*c.inChannels,Gt=kt;for(let Ct=0;Ct<c.inChannels;++Ct){let vt=E[$t+Ct];for(let Vt=0;Vt<c.outChannels;++Vt)$[pt+Vt]+=vt*A[Gt+Vt];Gt+=c.outChannels}}}}}}}}return e.makeTensorInfo(v.shape,v.dtype,v.values)}var hx={kernelName:Qs,backendName:"cpu",kernelFunc:d2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function h2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,dy:s}=t,{strides:a,pad:i,filterShape:p}=o;P([n,s],"conv3dBackpropFilterV2");let c=w.computeStrides(n.shape),l=w.computeStrides(s.shape),u=C.computeConv3DInfo(n.shape,p,a,1,i),m=u.strideDepth,f=u.strideHeight,h=u.strideWidth,x=u.filterDepth,d=u.filterHeight,b=u.filterWidth,k=new Nt(u.filterShape,"float32"),I=k.values,[v,E,A,$]=k.strides,D=e.data.get(s.dataId).values,[_,O,R,z]=l,M=e.data.get(n.dataId).values,[V,B,L,q]=c,G=u.padInfo.front,W=u.padInfo.left,U=u.padInfo.top;for(let K=0;K<x;++K){let Z=Math.max(0,Math.ceil((G-K)/m)),j=Math.min(u.outDepth,(u.inDepth+G-K)/m),J=K*v;for(let X=0;X<d;++X){let tt=Math.max(0,Math.ceil((U-X)/f)),nt=Math.min(u.outHeight,(u.inHeight+U-X)/f),pt=X*E+J;for(let it=0;it<b;++it){let dt=Math.max(0,Math.ceil((W-it)/h)),ht=Math.min(u.outWidth,(u.inWidth+W-it)/h),kt=it*A+pt;for(let $t=0;$t<u.inChannels;++$t){let Gt=$t*$+kt;for(let Ct=0;Ct<u.outChannels;++Ct){let vt=0;for(let Vt=0;Vt<u.batchSize;++Vt){let Mt=Vt*V,mr=Vt*_;for(let Qt=Z;Qt<j;++Qt){let ve=(K+Qt*m-G)*B+Mt,jr=Qt*O+mr;for(let We=tt;We<nt;++We){let Er=(X+We*f-U)*L+ve,Ar=We*R+jr;for(let $r=dt;$r<ht;++$r){let nc=(it+$r*h-W)*q+Er,sc=$r*z+Ar;vt+=M[nc+$t]*D[sc+Ct]}}}}I[Gt+Ct]=vt}}}}}return e.makeTensorInfo(k.shape,k.dtype,k.values)}var gx={kernelName:ku,backendName:"cpu",kernelFunc:h2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function g2(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,filter:s}=t,{pad:a,strides:i,inputShape:p}=o;P([n],"conv3dBackpropInputV2");let c=w.computeStrides(n.shape),l=w.computeStrides(s.shape),u=C.computeConv3DInfo(p,s.shape,i,1,a),m=new Nt(u.inShape,"float32"),f=m.values,[h,x,d,b]=m.strides,k=e.data.get(n.dataId).values,[I,v,E,A]=c,$=e.data.get(s.dataId).values,[D,_,O,R]=l,{batchSize:z,filterDepth:M,filterHeight:V,filterWidth:B,inChannels:L,inDepth:q,inHeight:G,inWidth:W,outChannels:U,outDepth:K,outHeight:Z,outWidth:j,strideDepth:J,strideHeight:X,strideWidth:tt}=u,nt=M-1-u.padInfo.front,pt=V-1-u.padInfo.top,it=B-1-u.padInfo.left;for(let dt=0;dt<z;++dt)for(let ht=0;ht<L;++ht)for(let kt=0;kt<q;++kt){let $t=kt-nt,Gt=Math.max(0,Math.ceil($t/J)),Ct=Math.min(K,(M+$t)/J);for(let vt=0;vt<G;++vt){let Vt=vt-pt,Mt=Math.max(0,Math.ceil(Vt/X)),mr=Math.min(Z,(V+Vt)/X);for(let Qt=0;Qt<W;++Qt){let vr=Qt-it,ve=Math.max(0,Math.ceil(vr/tt)),jr=Math.min(j,(B+vr)/tt),We=0;for(let fr=Gt;fr<Ct;++fr){let Er=fr*J-$t;for(let Ar=Mt;Ar<mr;++Ar){let $r=Ar*X-Vt;for(let nn=ve;nn<jr;++nn){let nc=nn*tt-vr,sc=I*dt+v*fr+E*Ar+A*nn,j0=D*(M-1-Er)+_*(V-1-$r)+O*(B-1-nc)+R*ht;for(let Rs=0;Rs<U;++Rs){let X0=k[sc+Rs],Y0=$[j0+Rs];We+=X0*Y0}}}}f[h*dt+x*kt+d*vt+b*Qt+ht]=We}}}return e.makeTensorInfo(m.shape,m.dtype,m.values)}var yx={kernelName:ta,backendName:"cpu",kernelFunc:g2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var y2=ot("Cos",r=>Math.cos(r)),xx={kernelName:"Cos",backendName:"cpu",kernelFunc:y2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var x2=ot(Nn,r=>Math.cosh(r)),bx={kernelName:Nn,backendName:"cpu",kernelFunc:x2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function b2(r){let{inputs:t,backend:e,attrs:o}=r,{image:n,boxes:s,boxInd:a}=t,{cropSize:i,method:p,extrapolationValue:c}=o,[l,u,m,f]=n.shape,h=s.shape[0],[x,d]=i,b=et([h,x,d,f],"float32"),k=e.data.get(s.dataId).values,I=e.data.get(a.dataId).values,v=e.data.get(n.dataId).values,E=w.computeStrides(n.shape),A=w.computeStrides(b.shape);for(let $=0;$<h;$++){let D=$*4,_=k[D],O=k[D+1],R=k[D+2],z=k[D+3],M=I[$];if(M>=l)continue;let V=x>1?(R-_)*(u-1)/(x-1):0,B=d>1?(z-O)*(m-1)/(d-1):0;for(let L=0;L<x;L++){let q=x>1?_*(u-1)+L*V:.5*(_+R)*(u-1);if(q<0||q>u-1){for(let G=0;G<d;G++)for(let W=0;W<f;W++){let U=W+G*A[2]+L*A[1]+$*A[0];b.values[U]=c}continue}if(p==="bilinear"){let G=Math.floor(q),W=Math.ceil(q),U=q-G;for(let K=0;K<d;K++){let Z=d>1?O*(m-1)+K*B:.5*(O+z)*(m-1);if(Z<0||Z>m-1){for(let tt=0;tt<f;tt++){let nt=tt+K*A[2]+L*A[1]+$*A[0];b.values[nt]=c}continue}let j=Math.floor(Z),J=Math.ceil(Z),X=Z-j;for(let tt=0;tt<f;tt++){let nt=tt+j*E[2]+G*E[1]+M*E[0],pt=v[nt];nt=tt+J*E[2]+G*E[1]+M*E[0];let it=v[nt];nt=tt+j*E[2]+W*E[1]+M*E[0];let dt=v[nt];nt=tt+J*E[2]+W*E[1]+M*E[0];let ht=v[nt],kt=pt+(it-pt)*X,$t=dt+(ht-dt)*X;nt=tt+K*A[2]+L*A[1]+$*A[0],b.values[nt]=kt+($t-kt)*U}}}else for(let G=0;G<d;++G){let W=d>1?O*(m-1)+G*B:.5*(O+z)*(m-1);if(W<0||W>m-1){for(let Z=0;Z<f;Z++){let j=Z+G*A[2]+L*A[1]+$*A[0];b.values[j]=c}continue}let U=Math.round(W),K=Math.round(q);for(let Z=0;Z<f;Z++){let j=Z+U*E[2]+K*E[1]+M*E[0],J=Z+G*A[2]+L*A[1]+$*A[0];b.values[J]=v[j]}}}}return e.makeTensorInfo(b.shape,b.dtype,b.values)}var Nx={kernelName:oa,backendName:"cpu",kernelFunc:b2};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function N2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,exclusive:a,reverse:i}=o;P(n,"cumprod");let p=C.getAxesPermutation([s],n.shape.length),c=n;p!=null&&(c=_t({inputs:{x:n},backend:e,attrs:{perm:p}}));let l=C.getInnerMostAxes(1,n.shape.length)[0];if(l!==c.shape.length-1)throw new Error("backend.cumprod in CPU expects an inner-most "+"axis=".concat(c.shape.length-1," but got axis=").concat(l));let u=Ae(c.dtype,"int32"),m=w.makeOnesTypedArray(w.sizeFromShape(c.shape),u),f=e.data.get(c.dataId).values,h=c.shape[c.shape.length-1],x=i?(b,k)=>b+h-k-1:(b,k)=>b+k;for(let b=0;b<f.length;b+=h)for(let k=0;k<h;k++){let I=x(b,k);if(k===0)m[I]=a?1:f[I];else{let v=x(b,k-1);m[I]=a?f[v]*m[v]:f[I]*m[v]}}let d=e.makeTensorInfo(c.shape,u,m);if(p!=null){let b=C.getUndoAxesPermutation(p),k=_t({inputs:{x:d},backend:e,attrs:{perm:b}});return e.disposeIntermediateTensorInfo(d),e.disposeIntermediateTensorInfo(c),k}return d}var wx={kernelName:ea,backendName:"cpu",kernelFunc:N2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function w2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,exclusive:a,reverse:i}=o;P(n,"cumsum");let p=C.getAxesPermutation([s],n.shape.length),c=n;p!=null&&(c=_t({inputs:{x:n},backend:e,attrs:{perm:p}}));let l=C.getInnerMostAxes(1,n.shape.length)[0];if(l!==c.shape.length-1)throw new Error("backend.cumsum in CPU expects an inner-most "+"axis=".concat(c.shape.length-1," but got axis=").concat(l));let u=Ae(c.dtype,"int32"),m=w.makeZerosTypedArray(w.sizeFromShape(c.shape),u),f=e.data.get(c.dataId).values,h=c.shape[c.shape.length-1],x=i?(b,k)=>b+h-k-1:(b,k)=>b+k;for(let b=0;b<f.length;b+=h)for(let k=0;k<h;k++){let I=x(b,k);if(k===0)m[I]=a?0:f[I];else{let v=x(b,k-1);m[I]=a?f[v]+m[v]:f[I]+m[v]}}let d=e.makeTensorInfo(c.shape,u,m);if(p!=null){let b=C.getUndoAxesPermutation(p),k=_t({inputs:{x:d},backend:e,attrs:{perm:b}});return e.disposeIntermediateTensorInfo(d),e.disposeIntermediateTensorInfo(c),k}return d}var Tx={kernelName:ra,backendName:"cpu",kernelFunc:w2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function T2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,weights:s}=t,{size:a,binaryOutput:i}=o;if(n.shape.length===1){let p=e.data.get(n.dataId).values,c=e.data.get(s.dataId).values,l=_p(p,c,s.dtype,s.shape,a);return e.makeTensorInfo([a],s.dtype,l)}else if(n.shape.length===2){let p=e.bufferSync(n),c=e.bufferSync(s),l=Pg(p,c,a,i);return e.makeTensorInfo(l.shape,s.dtype,l.values)}throw new Error("Error in denseBincount: input must be at most rank 2, but got rank"+"".concat(n.shape.length,"."))}var Sx={kernelName:na,backendName:"cpu",kernelFunc:T2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function S2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{blockSize:s,dataFormat:a}=o;w.assert(a==="NHWC",()=>"Only NHWC dataFormat supported on CPU for depthToSpace. Got ".concat(a));let i=n.shape[0],p=n.shape[1],c=n.shape[2],l=n.shape[3],u=p*s,m=c*s,f=l/(s*s),h=e.data.get(n.dataId).values,x=new Float32Array(i*u*m*f),d=0;for(let b=0;b<i;++b)for(let k=0;k<u;++k){let I=Math.floor(k/s),v=k%s;for(let E=0;E<m;++E){let A=Math.floor(E/s),$=E%s,D=(v*s+$)*f;for(let _=0;_<f;++_){let R=_+D+l*(A+c*(I+p*b));x[d++]=h[R]}}}return e.makeTensorInfo([i,u,m,f],n.dtype,x)}var Ix={kernelName:sa,backendName:"cpu",kernelFunc:S2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Ll(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,filter:s}=t,{strides:a,pad:i,dilations:p,dimRoundingMode:c}=o;P([n,s],"depthwiseConv2DNative");let l=w.computeStrides(n.shape),u=w.computeStrides(s.shape),m=p;m==null&&(m=[1,1]),w.assert(C.eitherStridesOrDilationsAreOne(a,m),()=>"Error in depthwiseConv2d: Either strides or dilations must be "+"1. Got strides ".concat(a," and dilations '").concat(m,"'"));let f=C.computeConv2DInfo(n.shape,s.shape,a,m,i,c,!0),{filterHeight:h,filterWidth:x,dilationHeight:d,dilationWidth:b,padInfo:k}=f,I=k.left,v=k.top,E=f.outChannels/f.inChannels,A=new Nt(f.outShape,n.dtype),$=e.data.get(n.dataId).values,D=e.data.get(s.dataId).values,_=A.values;for(let O=0;O<f.batchSize;++O){let R=O*l[0],z=O*A.strides[0];for(let M=0;M<f.outHeight;++M){let V=z+M*A.strides[1],B=M*f.strideHeight-v;for(let L=0;L<h;++L){let q=B+L*d;if(q<0||q>=f.inHeight)continue;let G=L*u[0],W=R+q*l[1];for(let U=0;U<f.outWidth;++U){let K=V+U*A.strides[2],Z=U*f.strideWidth-I;for(let j=0;j<x;++j){let J=Z+j*b;if(J<0||J>=f.inWidth)continue;let X=G+j*u[1],tt=W+J*f.inChannels,nt=K,pt=X;for(let it=0;it<f.inChannels;++it){let dt=$[tt+it];for(let ht=0;ht<E;++ht)_[nt+ht]+=dt*D[pt+ht];nt+=E,pt+=E}}}}}}return e.makeTensorInfo(A.shape,A.dtype,A.values)}var kx={kernelName:aa,backendName:"cpu",kernelFunc:Ll};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function I2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,dy:s}=t,{strides:a,dilations:i,pad:p,dimRoundingMode:c,filterShape:l}=o;P([n,s],"depthwiseConv2dNativeBackpropFilter");let u=C.computeConv2DInfo(n.shape,l,a,i,p,c,!0),{strideHeight:m,strideWidth:f,filterHeight:h,filterWidth:x}=u,d=new Nt(u.filterShape,"float32"),b=u.padInfo.left,k=u.padInfo.top,I=u.outChannels/u.inChannels,v=e.data.get(n.dataId).values,E=new Nt(n.shape,n.dtype,v),A=e.data.get(s.dataId).values,$=new Nt(s.shape,s.dtype,A);for(let D=0;D<h;++D){let _=Math.max(0,Math.ceil((k-D)/m)),O=Math.min(u.outHeight,(u.inHeight+k-D)/m);for(let R=0;R<x;++R){let z=Math.max(0,Math.ceil((b-R)/f)),M=Math.min(u.outWidth,(u.inWidth+b-R)/f);for(let V=0;V<u.outChannels;++V){let B=Math.trunc(V/I),L=V%I,q=0;for(let G=0;G<u.batchSize;++G)for(let W=_;W<O;++W){let U=D+W*m-k;for(let K=z;K<M;++K){let Z=R+K*f-b;q+=E.get(G,U,Z,B)*$.get(G,W,K,V)}}d.set(q,D,R,B,L)}}}return e.makeTensorInfo(d.shape,d.dtype,d.values)}var vx={kernelName:ia,backendName:"cpu",kernelFunc:I2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function k2(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,filter:s}=t,{strides:a,dilations:i,pad:p,dimRoundingMode:c,inputShape:l}=o;P([n,s],"depthwiseConv2DNativeBackpropInput");let u=w.computeStrides(n.shape),m=w.computeStrides(s.shape),f=C.computeConv2DInfo(l,s.shape,a,i,p,c,!0),h=new Nt(f.inShape,"float32"),x=h.values,[d,b,k]=h.strides,I=e.data.get(n.dataId).values,[v,E,A]=u,$=e.data.get(s.dataId).values,[D,_,O]=m,{batchSize:R,filterHeight:z,filterWidth:M,inChannels:V,inHeight:B,inWidth:L,outChannels:q,outHeight:G,outWidth:W,strideHeight:U,strideWidth:K}=f,Z=z-1-f.padInfo.top,j=M-1-f.padInfo.left,J=q/V;for(let X=0;X<R;++X)for(let tt=0;tt<V;++tt)for(let nt=0;nt<B;++nt){let pt=nt-Z,it=Math.max(0,Math.ceil(pt/U)),dt=Math.min(G,(z+pt)/U);for(let ht=0;ht<L;++ht){let kt=ht-j,$t=Math.max(0,Math.ceil(kt/K)),Gt=Math.min(W,(M+kt)/K),Ct=0;for(let vt=it;vt<dt;++vt){let Vt=vt*U-pt;for(let Mt=$t;Mt<Gt;++Mt){let mr=Mt*K-kt,Qt=v*X+E*vt+A*Mt,vr=D*(z-1-Vt)+_*(M-1-mr)+O*tt;for(let ve=0;ve<J;++ve){let jr=tt*J+ve,We=I[Qt+jr],fr=$[vr+ve];Ct+=We*fr}}}x[d*X+b*nt+k*ht+tt]=Ct}}return e.makeTensorInfo(h.shape,h.dtype,h.values)}var Ex={kernelName:pa,backendName:"cpu",kernelFunc:k2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function v2(r){let{inputs:t,backend:e}=r,{x:o}=t,n=w.sizeFromShape(o.shape),s=e.data.get(o.dataId).values,a=et([n,n],o.dtype),i=a.values;for(let c=0;c<s.length;c++)i[c*n+c]=s[c];let p=[...o.shape,...o.shape];return e.makeTensorInfo(p,a.dtype,a.values)}var Ax={kernelName:ca,backendName:"cpu",kernelFunc:v2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var $x={kernelName:la,backendName:"cpu",kernelFunc:({inputs:r,backend:t,attrs:e})=>{let{x:o,filter:n}=r,{strides:s,pad:a,dilations:i}=e,p=t,c=p.data.get(o.dataId).values,l=o.shape.length,u=p.data.get(n.dataId).values,m=n.shape.length,{batchSize:f,inHeight:h,inWidth:x,inChannels:d,outHeight:b,outWidth:k,padInfo:I,strideHeight:v,strideWidth:E,filterHeight:A,filterWidth:$,dilationHeight:D,dilationWidth:_,outShape:O}=C.computeDilation2DInfo(o.shape,n.shape,s,a,"NHWC",i),R=w.sizeFromShape(O),z=O.length,M=w.getArrayFromDType(o.dtype,R);for(let B=0;B<f;++B)for(let L=0;L<b;++L){let q=L*v-I.top;for(let G=0;G<k;++G){let W=G*E-I.left;for(let U=0;U<d;++U){let K=Number.MIN_SAFE_INTEGER;for(let j=0;j<A;++j){let J=q+j*D;if(J>=0&&J<h)for(let X=0;X<$;++X){let tt=W+X*_;if(tt>=0&&tt<x){let nt=w.locToIndex([B,J,tt,U],l,w.computeStrides(o.shape)),pt=w.locToIndex([j,X,U],m,w.computeStrides(n.shape)),it=c[nt]+u[pt];it>K&&(K=it)}}}let Z=w.locToIndex([B,L,G,U],z,w.computeStrides(O));M[Z]=K}}}return{dataId:p.write(w.toTypedArray(M,o.dtype),O,o.dtype),shape:O,dtype:o.dtype}}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Cx={kernelName:xc,backendName:"cpu",kernelFunc:({inputs:r,backend:t,attrs:e})=>{let{x:o,filter:n,dy:s}=r,{strides:a,pad:i,dilations:p}=e,c=t,l=w.toNestedArray(o.shape,c.data.get(o.dataId).values),u=w.toNestedArray(n.shape,c.data.get(n.dataId).values),{batchSize:m,inHeight:f,inWidth:h,inChannels:x,outHeight:d,outWidth:b,padInfo:k,strideHeight:I,strideWidth:v,filterHeight:E,filterWidth:A,dilationHeight:$,dilationWidth:D,outShape:_}=C.computeDilation2DInfo(o.shape,n.shape,a,i,"NHWC",p);w.assert(s.rank===_.length,()=>"Error in ".concat(xc,", dy ")+"must have the same rank as output ".concat(_.length,", but got ")+"".concat(s.rank));let O=w.toNestedArray(_,c.data.get(s.dataId).values),R=w.makeZerosNestedTypedArray(n.shape,n.dtype);for(let M=0;M<m;++M)for(let V=0;V<d;++V){let B=V*I-k.top;for(let L=0;L<b;++L){let q=L*v-k.left;for(let G=0;G<x;++G){let W=Number.MIN_SAFE_INTEGER,U=0,K=0;for(let Z=0;Z<E;++Z){let j=B+Z*$;if(j>=0&&j<f)for(let J=0;J<A;++J){let X=q+J*D;if(X>=0&&X<h){let tt=l[M][j][X][G]+u[Z][J][G];tt>W&&(W=tt,U=Z,K=J)}}}R[U][K][G]+=O[M][V][L][G]}}}return{dataId:c.write(w.toTypedArray(R,o.dtype),n.shape,n.dtype),shape:n.shape,dtype:n.dtype}}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Dx={kernelName:yc,backendName:"cpu",kernelFunc:({inputs:r,backend:t,attrs:e})=>{let{x:o,filter:n,dy:s}=r,{strides:a,pad:i,dilations:p}=e,c=t,l=w.toNestedArray(o.shape,c.data.get(o.dataId).values),u=w.toNestedArray(n.shape,c.data.get(n.dataId).values),{batchSize:m,inHeight:f,inWidth:h,inChannels:x,outHeight:d,outWidth:b,padInfo:k,strideHeight:I,strideWidth:v,filterHeight:E,filterWidth:A,dilationHeight:$,dilationWidth:D,outShape:_}=C.computeDilation2DInfo(o.shape,n.shape,a,i,"NHWC",p);w.assert(s.rank===_.length,()=>"Error in ".concat(yc,", dy ")+"must have the same rank as output ".concat(_.length,", but got ")+"".concat(s.rank));let O=w.toNestedArray(_,c.data.get(s.dataId).values),R=w.makeZerosNestedTypedArray(o.shape,o.dtype);for(let M=0;M<m;++M)for(let V=0;V<d;++V){let B=V*I-k.top;for(let L=0;L<b;++L){let q=L*v-k.left;for(let G=0;G<x;++G){let W=Number.MIN_SAFE_INTEGER,U=B<0?0:B,K=q<0?0:q;for(let Z=0;Z<E;++Z){let j=B+Z*$;if(j>=0&&j<f)for(let J=0;J<A;++J){let X=q+J*D;if(X>=0&&X<h){let tt=l[M][j][X][G]+u[Z][J][G];tt>W&&(W=tt,U=j,K=X)}}}R[M][U][K][G]+=O[M][V][L][G]}}}return{dataId:c.write(w.toTypedArray(R,o.dtype),o.shape,o.dtype),shape:o.shape,dtype:o.dtype}}};/**
 * @license
 * Copyright 2023 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function E2(r){let{inputs:t,backend:e,attrs:o}=r,{image:n}=t,{canvas:s,options:a}=o,{contextOptions:i,imageOptions:p}=a||{},c=p?.alpha||1,l=i?.contextType||"2d";if(l!=="2d")throw new Error("Context type ".concat(i.contextType," is not supported by the CPU backend."));let u=s.getContext(l,i?.contextAttributes||{});if(u==null)throw new Error("Could not get the context with ".concat(l," type."));let[m,f]=n.shape.slice(0,2),h=n.shape.length===2?1:n.shape[2],x=e.data.get(n.dataId).values,d=n.dtype==="float32"?255:1,b=new Uint8ClampedArray(f*m*4);for(let I=0;I<m*f;++I){let v=[0,0,0,255*c];for(let A=0;A<h;A++){let $=x[I*h+A];if(n.dtype==="float32"){if($<0||$>1)throw new Error("Tensor values for a float32 Tensor must be in the "+"range [0 - 1] but encountered ".concat($,"."))}else if(n.dtype==="int32"&&($<0||$>255))throw new Error("Tensor values for a int32 Tensor must be in the "+"range [0 - 255] but encountered ".concat($,"."));h===1?(v[0]=$*d,v[1]=$*d,v[2]=$*d):v[A]=$*d}let E=I*4;b[E+0]=Math.round(v[0]),b[E+1]=Math.round(v[1]),b[E+2]=Math.round(v[2]),b[E+3]=Math.round(v[3])}s.width=f,s.height=m;let k=new ImageData(b,f,m);return u.putImageData(k,0,0),n}var Fx={kernelName:vu,backendName:"cpu",kernelFunc:E2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function kr(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o;P(n,"sum");let i;n.dtype==="bool"?i=ze({inputs:{x:n},backend:e,attrs:{dtype:"int32"}}):i=oe({inputs:{x:n},backend:e});let p=i.shape.length,c=w.parseAxisParam(s,i.shape),l=C.getAxesPermutation(c,p),u=c,m=i;l!=null&&(m=_t({inputs:{x:i},backend:e,attrs:{perm:l}}),u=C.getInnerMostAxes(u.length,p)),C.assertAxesAreInnerMostDims("sum",u,m.shape.length);let[f,h]=C.computeOutAndReduceShapes(m.shape,u),x=C.upcastType(m.dtype,"int32"),d=Zo(e,f,x),b=w.sizeFromShape(h),k=e.data.get(d.dataId).values,I=e.data.get(m.dataId).values;for(let v=0;v<k.length;++v){let E=v*b,A=0;for(let $=0;$<b;++$)A+=I[E+$];k[v]=A}if(a){let v=C.expandShapeToKeepDim(d.shape,c),E=d;d=ft({inputs:{x:d},backend:e,attrs:{shape:v}}),e.disposeIntermediateTensorInfo(E)}return e.disposeIntermediateTensorInfo(i),l!=null&&e.disposeIntermediateTensorInfo(m),d}var _x={kernelName:"Sum",backendName:"cpu",kernelFunc:kr};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function A2(r){let{inputs:t,backend:e,attrs:o}=r,{equation:n}=o,s=t,{allDims:a,summedDims:i,idDims:p}=C.decodeEinsumEquation(n,s.length);C.checkEinsumDimSizes(a.length,p,s);let{path:c,steps:l}=C.getEinsumComputePath(i,p),u=l.length,m=null,f=a.length,h=[];for(let x=0;x<u;++x){for(let d of l[x]){let{permutationIndices:b,expandDims:k}=C.getEinsumPermutation(f,p[d]),I;C.isIdentityPermutation(b)?I=s[d]:(I=_t({inputs:{x:s[d]},backend:e,attrs:{perm:b}}),h.push(I));let v=I.shape.slice();for(let E=0;E<k.length;++E)v.splice(k[E],0,1);w.arraysEqual(I.shape,v)||(I=ft({inputs:{x:I},backend:e,attrs:{shape:v}}),h.push(I)),m===null?m=I:(m=wo({inputs:{a:I,b:m},backend:e}),h.push(m))}x<u-1&&(c[x]>=0&&(m=kr({inputs:{x:m},backend:e,attrs:{axis:c[x]-(a.length-f),keepDims:!1}}),h.push(m)),f--)}for(let x of h)x!==m&&e.disposeIntermediateTensorInfo(x);return m}var Ox={kernelName:ua,backendName:"cpu",kernelFunc:A2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $2(r){let{inputs:t,backend:e}=r,{dy:o,y:n}=t;P([o,n],"eluGrad");let s=new Float32Array(w.sizeFromShape(n.shape)),a=e.data.get(n.dataId).values,i=e.data.get(o.dataId).values;for(let p=0;p<a.length;++p){let c=a[p];c>=0?s[p]=i[p]:s[p]=i[p]*(c+1)}return e.makeTensorInfo(n.shape,"float32",s)}var Rx={kernelName:Eu,backendName:"cpu",kernelFunc:$2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var C2=C.ERF_P,D2=C.ERF_A1,F2=C.ERF_A2,_2=C.ERF_A3,O2=C.ERF_A4,R2=C.ERF_A5,M2=ot("Erf",r=>{let t=Math.sign(r),e=Math.abs(r),o=1/(1+C2*e);return t*(1-((((R2*o+O2)*o+_2)*o+F2)*o+D2)*o*Math.exp(-e*e))}),Mx={kernelName:"Erf",backendName:"cpu",kernelFunc:M2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function tn(r){let{inputs:t,backend:e,attrs:o}=r,{input:n}=t,{dim:s}=o,a=n.shape.length,i=n.shape.slice(),p=s;return s<0&&(w.assert(-(a+1)<=s,()=>"Axis must be in the interval [".concat(-(a+1),", ").concat(a,"]")),p=a+s+1),i.splice(p,0,1),ft({inputs:{x:n},backend:e,attrs:{shape:i}})}var Px={kernelName:ma,backendName:"cpu",kernelFunc:tn};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var P2=mt((r,t)=>r/t),vs=xt(wn,P2),Es={kernelName:wn,backendName:"cpu",kernelFunc:vs};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Bp(r,t,e){let o=r.shape,n=o[0],s=o[1],a=e.data.get(r.dataId),i=a.complexTensorInfos.real,p=a.complexTensorInfos.imag,c=[n,s],l=w.sizeFromShape(c),u=w.getTypedArrayFromDType("float32",l),m=w.getTypedArrayFromDType("float32",l);for(let d=0;d<n;d++){let b=Ge({inputs:{x:i},backend:e,attrs:{begin:[d,0],size:[1,s]}}),k=Ge({inputs:{x:p},backend:e,attrs:{begin:[d,0],size:[1,s]}}),I=Ut({inputs:{real:b,imag:k},backend:e}),{real:v,imag:E}=B2(I,t,e),A=C.mergeRealAndImagArrays(v,E);for(let $=0;$<s;$++){let D=C.getComplexWithIndex(A,$);u[d*s+$]=D.real,m[d*s+$]=D.imag}e.disposeIntermediateTensorInfo(b),e.disposeIntermediateTensorInfo(k),e.disposeIntermediateTensorInfo(I)}let f=e.makeTensorInfo(c,"float32",u),h=e.makeTensorInfo(c,"float32",m),x=Ut({inputs:{real:f,imag:h},backend:e});return e.disposeIntermediateTensorInfo(f),e.disposeIntermediateTensorInfo(h),x}function B2(r,t,e){let o=w.sizeFromShape(r.shape),n=e.data.get(r.dataId),s=e.data.get(n.complexTensorInfos.real.dataId).values,a=e.data.get(n.complexTensorInfos.imag.dataId).values;if(V2(o)){let i=Gl(s,a,o,t,e),p=[r.shape[0],r.shape[1]];if(t){let c=e.makeTensorInfo(p,"float32",i.real),l=e.makeTensorInfo(p,"float32",i.imag),u=e.makeTensorInfo([],"float32",w.createScalarValue(o,"float32")),m=oe({inputs:{x:u},backend:e}),f=Es.kernelFunc({inputs:{a:c,b:u},backend:e}),h=Es.kernelFunc({inputs:{a:l,b:m},backend:e}),x=e.data.get(f.dataId).values,d=e.data.get(h.dataId).values;return e.disposeIntermediateTensorInfo(c),e.disposeIntermediateTensorInfo(l),e.disposeIntermediateTensorInfo(u),e.disposeIntermediateTensorInfo(m),e.disposeIntermediateTensorInfo(f),e.disposeIntermediateTensorInfo(h),{real:x,imag:d}}return i}else{let i=C.mergeRealAndImagArrays(s,a),p=z2(i,o,t);return C.splitRealAndImagArrays(p)}}function V2(r){return(r&r-1)===0}function Gl(r,t,e,o,n){if(e===1)return{real:r,imag:t};let s=C.mergeRealAndImagArrays(r,t),a=e/2,i=C.complexWithEvenIndex(s),p=i.real,c=i.imag,l=[p.length],u=n.makeTensorInfo(l,"float32",p),m=n.makeTensorInfo(l,"float32",c),f=Ut({inputs:{real:u,imag:m},backend:n}),h=C.complexWithOddIndex(s),x=h.real,d=h.imag,b=[x.length],k=n.makeTensorInfo(b,"float32",x),I=n.makeTensorInfo(b,"float32",d),v=Ut({inputs:{real:k,imag:I},backend:n}),E=Gl(p,c,a,o,n),A=E.real,$=E.imag,D=[A.length],_=n.makeTensorInfo(D,"float32",A),O=n.makeTensorInfo(D,"float32",$),R=Ut({inputs:{real:_,imag:O},backend:n}),z=Gl(x,d,a,o,n),M=z.real,V=z.imag,B=[M.length],L=n.makeTensorInfo(B,"float32",M),q=n.makeTensorInfo(B,"float32",V),G=Ut({inputs:{real:L,imag:q},backend:n}),W=C.exponents(e,o),U=[W.real.length],K=n.makeTensorInfo(U,"float32",W.real),Z=n.makeTensorInfo(U,"float32",W.imag),j=Ut({inputs:{real:K,imag:Z},backend:n}),J=wo({inputs:{a:j,b:G},backend:n}),X=lr({inputs:{a:R,b:J},backend:n}),tt=Is({inputs:{a:R,b:J},backend:n}),nt=Ve({inputs:{input:X},backend:n}),pt=Ve({inputs:{input:tt},backend:n}),it=ur({inputs:{input:X},backend:n}),dt=ur({inputs:{input:tt},backend:n}),ht=Ur({inputs:[nt,pt],backend:n,attrs:{axis:0}}),kt=Ur({inputs:[it,dt],backend:n,attrs:{axis:0}}),$t=n.data.get(ht.dataId).values,Gt=n.data.get(kt.dataId).values;return n.disposeIntermediateTensorInfo(u),n.disposeIntermediateTensorInfo(m),n.disposeIntermediateTensorInfo(f),n.disposeIntermediateTensorInfo(k),n.disposeIntermediateTensorInfo(I),n.disposeIntermediateTensorInfo(v),n.disposeIntermediateTensorInfo(_),n.disposeIntermediateTensorInfo(O),n.disposeIntermediateTensorInfo(R),n.disposeIntermediateTensorInfo(L),n.disposeIntermediateTensorInfo(q),n.disposeIntermediateTensorInfo(G),n.disposeIntermediateTensorInfo(K),n.disposeIntermediateTensorInfo(Z),n.disposeIntermediateTensorInfo(j),n.disposeIntermediateTensorInfo(J),n.disposeIntermediateTensorInfo(X),n.disposeIntermediateTensorInfo(tt),n.disposeIntermediateTensorInfo(nt),n.disposeIntermediateTensorInfo(it),n.disposeIntermediateTensorInfo(pt),n.disposeIntermediateTensorInfo(dt),n.disposeIntermediateTensorInfo(ht),n.disposeIntermediateTensorInfo(kt),{real:$t,imag:Gt}}function z2(r,t,e){let o=new Float32Array(t*2);for(let n=0;n<t;n++){let s=0,a=0;for(let i=0;i<t;i++){let p=C.exponent(n*i,t,e),c=C.getComplexWithIndex(r,i);s+=c.real*p.real-c.imag*p.imag,a+=c.real*p.imag+c.imag*p.real}e&&(s/=t,a/=t),C.assignToTypedArray(o,s,a,n)}return o}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function L2(r){let{inputs:t,backend:e}=r,{input:o}=t,n=w.sizeFromShape(o.shape),s=o.shape[o.shape.length-1],a=n/s,i=ft({inputs:{x:o},backend:e,attrs:{shape:[a,s]}}),p=Bp(i,!1,e),c=ft({inputs:{x:p},backend:e,attrs:{shape:o.shape}});return e.disposeIntermediateTensorInfo(i),e.disposeIntermediateTensorInfo(p),c}var Bx={kernelName:"FFT",backendName:"cpu",kernelFunc:L2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function As(r){let{backend:t,attrs:e}=r,{shape:o,value:n,dtype:s}=e,a=s||w.inferDtype(n),i=w.getArrayFromDType(a,w.sizeFromShape(o));return G2(i,n,a),t.makeTensorInfo(o,a,i)}var Vx={kernelName:fa,backendName:"cpu",kernelFunc:As};function G2(r,t,e){r.fill(t)}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var zx={kernelName:da,backendName:"cpu",kernelFunc:({inputs:r,attrs:t,backend:e})=>{let{image:o}=r,n=e,s=w.getTypedArrayFromDType(o.dtype,w.sizeFromShape(o.shape)),[a,i,p,c]=o.shape,l=n.data.get(o.dataId).values;for(let m=0;m<a;m++){let f=m*p*i*c;for(let h=0;h<i;h++){let x=h*(p*c);for(let d=0;d<p;d++){let b=d*c;for(let k=0;k<c;k++){let I=Math.round(p-d-1),v=f+x+b+k,E=l[v];if(I>=0&&I<p){let A=I*c,$=f+x+A+k;E=l[$]}s[v]=E}}}}return{dataId:n.write(s,o.shape,o.dtype),shape:o.shape,dtype:o.dtype}}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function W2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,filter:s,bias:a,preluActivationWeights:i}=t,{strides:p,pad:c,dataFormat:l,dilations:u,dimRoundingMode:m,activation:f,leakyreluAlpha:h}=o,x=zl({inputs:{x:n,filter:s},backend:e,attrs:{strides:p,pad:c,dataFormat:l,dilations:u,dimRoundingMode:m}});if(a){let d=x;if(l==="NCHW"&&a.shape.length===1&&a.shape[0]!==1){let b=ft({inputs:{x:a},backend:e,attrs:{shape:[a.shape[0],1,1]}});x=lr({inputs:{a:x,b},backend:e}),e.disposeIntermediateTensorInfo(b)}else x=lr({inputs:{a:x,b:a},backend:e});e.disposeIntermediateTensorInfo(d)}if(f){let d=x;if(l==="NCHW"&&f==="prelu"&&i.shape.length===1&&i.shape[0]!==1){let b=ft({inputs:{x:i},backend:e,attrs:{shape:[i.shape[0],1,1]}});x=To(e,x,f,b,h),e.disposeIntermediateTensorInfo(b)}else x=To(e,x,f,i,h);e.disposeIntermediateTensorInfo(d)}return x}var Lx={kernelName:os,backendName:"cpu",kernelFunc:W2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function q2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,filter:s,bias:a,preluActivationWeights:i}=t,{strides:p,pad:c,dataFormat:l,dilations:u,dimRoundingMode:m,activation:f,leakyreluAlpha:h}=o,x=Ll({inputs:{x:n,filter:s},backend:e,attrs:{strides:p,pad:c,dataFormat:l,dilations:u,dimRoundingMode:m}});if(a){let d=x;x=lr({inputs:{a:x,b:a},backend:e}),e.disposeIntermediateTensorInfo(d)}if(f){let d=x;x=To(e,x,f,i,h),e.disposeIntermediateTensorInfo(d)}return x}var Gx={kernelName:ns,backendName:"cpu",kernelFunc:q2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function H2(r){let{inputs:t,backend:e}=r,{params:o,indices:n}=t,s=w.sizeFromShape(o.shape),a=n.shape,i=a[a.length-1],[p,c,l,u]=C.prepareAndValidate(o,n);if(c===0)return e.makeTensorInfo(p,o.dtype,[]);let m=e.data.get(n.dataId).values,f=e.bufferSync(o),h=Ug(m,f,o.dtype,c,i,l,u,o.shape,s);return e.makeTensorInfo(p,o.dtype,h.values)}var Wx={kernelName:ya,backendName:"cpu",kernelFunc:H2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function U2(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,indices:s}=t,{axis:a,batchDims:i}=o;P([n,s],"gatherV2");let p=w.parseAxisParam(a,n.shape)[0],c=e.data.get(s.dataId).values,l=n.shape[p];for(let v=0;v<c.length;++v){let E=c[v];w.assert(E<=l-1&&E>=0,()=>"GatherV2: the index value ".concat(E," is not in [0, ").concat(l-1,"]"))}let u=i;i==null&&(u=0);let m=w.sizeFromShape(s.shape),f=C.segment_util.collectGatherOpShapeInfo(n,s,p,u),h=ft({inputs:{x:n},backend:e,attrs:{shape:[f.batchSize,f.outerSize,f.dimSize,f.sliceSize]}}),x=ft({inputs:{x:s},backend:e,attrs:{shape:[f.batchSize,m/f.batchSize]}}),d=[f.batchSize,f.outerSize,m/f.batchSize,f.sliceSize],b=e.bufferSync(x),k=e.bufferSync(h),I=Kg(k,b,d);return e.disposeIntermediateTensorInfo(h),e.disposeIntermediateTensorInfo(x),e.makeTensorInfo(f.outputShape,I.dtype,I.values)}var qx={kernelName:ga,backendName:"cpu",kernelFunc:U2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function K2(r){let{inputs:t,backend:e}=r,{input:o}=t,n=w.sizeFromShape(o.shape),s=o.shape[o.shape.length-1],a=n/s,i=ft({inputs:{x:o},backend:e,attrs:{shape:[a,s]}}),p=Bp(i,!0,e),c=ft({inputs:{x:p},backend:e,attrs:{shape:o.shape}});return e.disposeIntermediateTensorInfo(i),e.disposeIntermediateTensorInfo(p),c}var Hx={kernelName:xa,backendName:"cpu",kernelFunc:K2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var j2=ot(An,r=>Number.isFinite(r)?1:0,"bool"),Ux={kernelName:An,backendName:"cpu",kernelFunc:j2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var X2=ot($n,r=>Math.abs(r)===1/0?1:0,"bool"),Kx={kernelName:$n,backendName:"cpu",kernelFunc:X2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Y2=ot(Cn,r=>Number.isNaN(r)?1:0,"bool"),jx={kernelName:Cn,backendName:"cpu",kernelFunc:Y2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Z2(r){let{backend:t,attrs:e}=r,{start:o,stop:n,num:s}=e,a=Jg(o,n,s);return t.makeTensorInfo([a.length],"float32",a)}var Xx={kernelName:wa,backendName:"cpu",kernelFunc:Z2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var J2=ot(_n,r=>Math.log1p(r)),Yx={kernelName:_n,backendName:"cpu",kernelFunc:J2};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Q2=mt((r,t)=>r&&t),tA=xt(On,Q2,null,"bool"),Zx={kernelName:On,backendName:"cpu",kernelFunc:tA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var eA=ot(Rn,r=>r?0:1,"bool"),Jx={kernelName:Rn,backendName:"cpu",kernelFunc:eA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var rA=mt((r,t)=>r||t),oA=xt(Mn,rA,null,"bool"),Qx={kernelName:Mn,backendName:"cpu",kernelFunc:oA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function nA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{depthRadius:s,bias:a,alpha:i,beta:p}=o;P(n,"LRN");let c=n.shape[3],l=c-1,u=e.data.get(n.dataId).values,m=w.sizeFromShape(n.shape),f=new Float32Array(m);function h(x){let d=x%c,b=x-d+Math.max(0,d-s),k=x-d+Math.min(d+s,l),I=0;for(;b<=k;b++){let v=u[b];I+=v*v}return I}for(let x=0;x<m;x++){let d=h(x),b=u[x]*Math.pow(a+i*d,-p);f[x]=b}return e.makeTensorInfo(n.shape,n.dtype,f)}var tb={kernelName:"LRN",backendName:"cpu",kernelFunc:nA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function sA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,y:s,dy:a}=t,{depthRadius:i,bias:p,alpha:c,beta:l}=o;P(a,"LRNGrad");let u=w.sizeFromShape(a.shape),m=a.shape[3],f=e.data.get(a.dataId).values,h=e.data.get(n.dataId).values,x=e.data.get(s.dataId).values,d=new Float32Array(u),b=u;for(let k=0;k<b;k++){let I=k%m,v=k-I+Math.max(0,I-i),E=k-I+Math.min(m,I+i+1),A=0;for(let $=v;$<E;$++)A+=Math.pow(h[$],2);A=c*A+p;for(let $=v;$<E;$++){let D=-2*c*l*h[$]*x[k]/A;k===$&&(D+=Math.pow(A,-l)),D*=f[k],d[$]+=D}}return e.makeTensorInfo(a.shape,n.dtype,d)}var eb={kernelName:Au,backendName:"cpu",kernelFunc:sA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Wl(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{reductionIndices:s,keepDims:a}=o,i=e,p=n.shape,c=p.length,l=w.parseAxisParam(s,p),u=l,m=C.getAxesPermutation(u,c),f=i.data.get(n.dataId).values;if(m!=null){let v=new Array(c);for(let E=0;E<v.length;E++)v[E]=p[m[E]];f=Op(f,p,n.dtype,m,v),u=C.getInnerMostAxes(u.length,c),p=v}P(n,"max"),C.assertAxesAreInnerMostDims("max",u,c);let[h,x]=C.computeOutAndReduceShapes(p,u),d=w.sizeFromShape(x),b=ty(f,d,h,n.dtype),k=i.write(b,h,n.dtype),I=h;return a&&(I=C.expandShapeToKeepDim(h,l)),{dataId:k,shape:I,dtype:n.dtype}}var rb={kernelName:"Max",backendName:"cpu",kernelFunc:Wl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function aA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t;P(n,"maxPool");let{filterSize:s,strides:a,pad:i,dimRoundingMode:p}=o,c=1;w.assert(C.eitherStridesOrDilationsAreOne(a,c),()=>"Error in maxPool: Either strides or dilations must be 1. "+"Got strides ".concat(a," and dilations '").concat(c,"'"));let l=C.computePool2DInfo(n.shape,s,a,c,i,p),u;if(l.filterWidth===1&&l.filterHeight===1&&w.arraysEqual(l.inShape,l.outShape))u=oe({inputs:{x:n},backend:e});else{let m=e.data.get(n.dataId).values,f=w.computeStrides(n.shape),h=Qo(m,n.shape,n.dtype,f,l,"max");u=e.makeTensorInfo(l.outShape,n.dtype,h.values)}return u}var ob={kernelName:Ta,backendName:"cpu",kernelFunc:aA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function iA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{filterSize:s,strides:a,pad:i,dimRoundingMode:p,dataFormat:c}=o;P(n,"maxPool3d");let l=C.computePool3DInfo(n.shape,s,a,1,i,p,c),u=e.data.get(n.dataId).values,m=Pp(u,n.shape,n.dtype,w.computeStrides(n.shape),l,"max");return e.makeTensorInfo(m.shape,"float32",m.values)}var nb={kernelName:Sa,backendName:"cpu",kernelFunc:iA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function pA(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,input:s}=t,{filterSize:a,strides:i,pad:p,dimRoundingMode:c}=o;P([n,s],"maxPool3DGrad");let l=C.computePool3DInfo(s.shape,a,i,1,p,c),u=e.bufferSync(s),m=Qy(u,l),f=l.strideDepth,h=l.strideHeight,x=l.strideWidth,d=l.dilationDepth,b=l.dilationHeight,k=l.dilationWidth,I=l.effectiveFilterDepth,v=l.effectiveFilterHeight,E=l.effectiveFilterWidth,A=I-1-l.padInfo.front,$=E-1-l.padInfo.left,D=v-1-l.padInfo.top,_=et(s.shape,"float32"),O=e.bufferSync(n);for(let R=0;R<l.batchSize;++R)for(let z=0;z<l.inChannels;++z)for(let M=0;M<l.inDepth;++M)for(let V=0;V<l.inHeight;++V)for(let B=0;B<l.inWidth;++B){let L=M-A,q=V-D,G=B-$,W=0;for(let U=0;U<I;U+=d){let K=(L+U)/f;if(!(K<0||K>=l.outDepth||Math.floor(K)!==K))for(let Z=0;Z<v;Z+=b){let j=(q+Z)/h;if(!(j<0||j>=l.outHeight||Math.floor(j)!==j))for(let J=0;J<E;J+=k){let X=(G+J)/x;if(X<0||X>=l.outWidth||Math.floor(X)!==X)continue;let tt=I*v*E-1-m.get(R,K,j,X,z),nt=U*v*E+Z*E+J,pt=tt===nt?1:0;if(pt===0)continue;let it=O.get(R,K,j,X,z);W+=it*pt}}}_.set(W,R,M,V,B,z)}return e.makeTensorInfo(_.shape,_.dtype,_.values)}var sb={kernelName:Cu,backendName:"cpu",kernelFunc:pA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function cA(r){let{inputs:t,backend:e,attrs:o}=r,{dy:n,input:s,output:a}=t,i=s;P([s,a],"maxPoolGrad");let{filterSize:p,strides:c,pad:l,dimRoundingMode:u}=o,m=C.computePool2DInfo(i.shape,p,c,1,l,u),f=e.data.get(i.dataId).values,h=et(m.outShape,i.dtype,Mp(f,i.shape,i.dtype,m).values),x=m.strideHeight,d=m.strideWidth,b=m.dilationHeight,k=m.dilationWidth,I=m.effectiveFilterHeight,v=m.effectiveFilterWidth,E=v-1-m.padInfo.left,A=I-1-m.padInfo.top,$=et(i.shape,"float32"),D=e.data.get(n.dataId).values,_=et(n.shape,"float32",D);for(let O=0;O<m.batchSize;++O)for(let R=0;R<m.inChannels;++R)for(let z=0;z<m.inHeight;++z)for(let M=0;M<m.inWidth;++M){let V=z-A,B=M-E,L=0;for(let q=0;q<I;q+=b){let G=(V+q)/x;if(!(G<0||G>=m.outHeight||Math.floor(G)!==G))for(let W=0;W<v;W+=k){let U=(B+W)/d;if(U<0||U>=m.outWidth||Math.floor(U)!==U)continue;let K=I*v-1-h.get(O,G,U,R),Z=q*v+W,j=K===Z?1:0;if(j===0)continue;let J=_.get(O,G,U,R);L+=J*j}}$.set(L,O,z,M,R)}return e.makeTensorInfo($.shape,$.dtype,$.values)}var ab={kernelName:$u,backendName:"cpu",kernelFunc:cA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ib(r,t,e,o,n){let s=w.computeStrides(t),a=Qo(r,t,e,s,n,"max"),i=Mp(r,t,e,n,!0,o);return[a.values,i.values]}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var pb={kernelName:Ia,backendName:"cpu",kernelFunc:({inputs:r,attrs:t,backend:e})=>{let{x:o}=r,{filterSize:n,strides:s,pad:a,includeBatchInIndex:i}=t,p=e;P(o,"MaxPoolWithArgmax");let c=p.data.get(o.dataId).values,l=C.computePool2DInfo(o.shape,n,s,[1,1],a),[u,m]=ib(c,o.shape,o.dtype,i,l),f=p.write(u,l.outShape,o.dtype),h=p.write(m,l.outShape,o.dtype);return[{dataId:f,shape:l.outShape,dtype:o.dtype},{dataId:h,shape:l.outShape,dtype:"int32"}]}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function lA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o,i=w.parseAxisParam(s,n.shape),c=C.computeOutAndReduceShapes(n.shape,i)[1],l=w.sizeFromShape(c),u=[],m=e.makeTensorInfo([],"float32",new Float32Array([l]));u.push(m);let f=ze({inputs:{x:n},backend:e,attrs:{dtype:"float32"}});u.push(f);let h=vs({inputs:{a:f,b:m},backend:e});u.push(h);let x=kr({inputs:{x:h},backend:e,attrs:{axis:s,keepDims:a}});return u.forEach(d=>e.disposeIntermediateTensorInfo(d)),x}var cb={kernelName:ka,backendName:"cpu",kernelFunc:lA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function uA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{axis:s,keepDims:a}=o;P(n,"min");let i=w.parseAxisParam(s,n.shape),p=i,c=C.getAxesPermutation(p,n.shape.length),l=n;c!=null&&(l=_t({inputs:{x:n},backend:e,attrs:{perm:c}}),p=C.getInnerMostAxes(p.length,n.shape.length)),C.assertAxesAreInnerMostDims("min",p,l.shape.length);let[u,m]=C.computeOutAndReduceShapes(l.shape,p),f=w.sizeFromShape(m),h=w.makeZerosTypedArray(w.sizeFromShape(u),l.dtype),x=e.data.get(l.dataId).values;for(let b=0;b<h.length;++b){let k=b*f,I=x[k];for(let v=0;v<f;++v){let E=x[k+v];(Number.isNaN(E)||E<I)&&(I=E)}h[b]=I}c!=null&&e.disposeIntermediateTensorInfo(l);let d=e.makeTensorInfo(u,l.dtype,h);if(a){let b=C.expandShapeToKeepDim(u,i),k=ft({inputs:{x:d},backend:e,attrs:{shape:b}});return e.disposeIntermediateTensorInfo(d),k}return d}var lb={kernelName:"Min",backendName:"cpu",kernelFunc:uA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function mA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{paddings:s,mode:a}=o;P(n,"mirrorPad");let i=s.map((I,v)=>I[0]+n.shape[v]+I[1]),p=s.map(I=>I[0]),c=s.map((I,v)=>I[0]+n.shape[v]),l=a==="reflect"?0:1,u=e.data.get(n.dataId).values,m=n.shape.length,f=w.computeStrides(n.shape),h=w.sizeFromShape(i),x=i.length,d=w.computeStrides(i),b=w.getTypedArrayFromDType(n.dtype,h);for(let I=0;I<h;I++){let v=w.indexToLoc(I,x,d);for(let A=0;A<x;A++)v[A]<p[A]?v[A]=p[A]*2-v[A]-l:v[A]>=c[A]&&(v[A]=(c[A]-1)*2-v[A]+l);v=v.map((A,$)=>A-p[$]);let E=w.locToIndex(v,m,f);b[I]=u[E]}return{dataId:e.write(b,i,n.dtype),shape:i,dtype:n.dtype}}var ub={kernelName:va,backendName:"cpu",kernelFunc:mA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var fA=mt(((r,t)=>{let e=r%t;return r<0&&t<0||r>=0&&t>=0?e:(e+t)%t})),dA=xt("Mod",fA),mb={kernelName:"Mod",backendName:"cpu",kernelFunc:dA};var db=ic(ml());/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ql(r){let{inputs:t,backend:e,attrs:o}=r,{logits:n}=t,{dim:s}=o,a=n.shape.length,i=s;if(i===-1&&(i=a-1),i!==a-1)throw Error("Softmax along a non-last dimension is not yet supported. "+"Logits was rank ".concat(a," and dim was ").concat(i));let p=w.parseAxisParam([i],n.shape),c=Wl({inputs:{x:n},backend:e,attrs:{reductionIndices:p,keepDims:!1}}),l=C.expandShapeToKeepDim(c.shape,p),u=ft({inputs:{x:c},backend:e,attrs:{shape:l}}),m=Is({inputs:{a:n,b:u},backend:e}),f=$l({inputs:{x:m},backend:e}),h=kr({inputs:{x:f},backend:e,attrs:{axis:p,keepDims:!1}}),x=ft({inputs:{x:h},backend:e,attrs:{shape:l}}),d=vs({inputs:{a:f,b:x},backend:e});return e.disposeIntermediateTensorInfo(c),e.disposeIntermediateTensorInfo(u),e.disposeIntermediateTensorInfo(m),e.disposeIntermediateTensorInfo(f),e.disposeIntermediateTensorInfo(h),e.disposeIntermediateTensorInfo(x),d}var fb={kernelName:Qa,backendName:"cpu",kernelFunc:ql};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hA(r){let{inputs:t,backend:e,attrs:o}=r,{logits:n}=t,{numSamples:s,seed:a,normalized:i}=o;P(n,"multinomial");let p=i?n:ql({inputs:{logits:n},backend:e,attrs:{dim:-1}}),c=p.shape[0],l=p.shape[1],u=e.data.get(p.dataId).values,m=[c,s],f=w.makeZerosTypedArray(w.sizeFromShape(m),"int32");for(let h=0;h<c;++h){let x=h*l,d=new Float32Array(l-1);d[0]=u[x];for(let I=1;I<d.length;++I)d[I]=d[I-1]+u[x+I];let b=db.alea(a.toString()),k=h*s;for(let I=0;I<s;++I){let v=b();f[k+I]=d.length;for(let E=0;E<d.length;E++)if(v<d[E]){f[k+I]=E;break}}}return i||e.disposeIntermediateTensorInfo(p),e.makeTensorInfo(m,"int32",f)}var hb={kernelName:Ea,backendName:"cpu",kernelFunc:hA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var gA=cr.nonMaxSuppressionV3Impl;function yA(r){let{inputs:t,backend:e,attrs:o}=r,{boxes:n,scores:s}=t,{maxOutputSize:a,iouThreshold:i,scoreThreshold:p}=o;P(n,"NonMaxSuppression");let c=e.data.get(n.dataId).values,l=e.data.get(s.dataId).values,{selectedIndices:u}=gA(c,l,a,i,p);return e.makeTensorInfo([u.length],"int32",new Int32Array(u))}var gb={kernelName:Aa,backendName:"cpu",kernelFunc:yA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var xA=cr.nonMaxSuppressionV4Impl;function bA(r){let{inputs:t,backend:e,attrs:o}=r,{boxes:n,scores:s}=t,{maxOutputSize:a,iouThreshold:i,scoreThreshold:p,padToMaxOutputSize:c}=o;P(n,"NonMaxSuppressionPadded");let l=e.data.get(n.dataId).values,u=e.data.get(s.dataId).values,{selectedIndices:m,validOutputs:f}=xA(l,u,a,i,p,c);return[e.makeTensorInfo([m.length],"int32",new Int32Array(m)),e.makeTensorInfo([],"int32",new Int32Array([f]))]}var yb={kernelName:$a,backendName:"cpu",kernelFunc:bA};/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var NA=cr.nonMaxSuppressionV5Impl;function wA(r){let{inputs:t,backend:e,attrs:o}=r,{boxes:n,scores:s}=t,{maxOutputSize:a,iouThreshold:i,scoreThreshold:p,softNmsSigma:c}=o;P(n,"NonMaxSuppressionWithScore");let l=e.data.get(n.dataId).values,u=e.data.get(s.dataId).values,m=a,f=i,h=p,x=c,{selectedIndices:d,selectedScores:b}=NA(l,u,m,f,h,x);return[e.makeTensorInfo([d.length],"int32",new Int32Array(d)),e.makeTensorInfo([b.length],"float32",new Float32Array(b))]}var xb={kernelName:Ca,backendName:"cpu",kernelFunc:wA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function TA(r){let{inputs:t,backend:e,attrs:o}=r,{indices:n}=t,{dtype:s,depth:a,onValue:i,offValue:p}=o;P(n,"oneHot");let c=w.sizeFromShape(n.shape),l=new Float32Array(c*a);l.fill(p);let u=e.data.get(n.dataId).values;for(let m=0;m<c;++m)u[m]>=0&&u[m]<a&&(l[m*a+u[m]]=i);return e.makeTensorInfo([...n.shape,a],s,l)}var bb={kernelName:Fa,backendName:"cpu",kernelFunc:TA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $s(r){let{inputs:t,backend:e}=r,{x:o}=t;if(o.dtype==="string")throw new Error("zerosLike is not supported for string tensors");if(o.dtype==="complex64"){let n=Ve({inputs:{input:o},backend:e}),s=$s({inputs:{x:n},backend:e}),a=ur({inputs:{input:o},backend:e}),i=$s({inputs:{x:a},backend:e}),p=Ut({inputs:{real:s,imag:i},backend:e});return e.disposeIntermediateTensorInfo(n),e.disposeIntermediateTensorInfo(s),e.disposeIntermediateTensorInfo(a),e.disposeIntermediateTensorInfo(i),p}else return As({backend:e,attrs:{shape:o.shape,value:0,dtype:o.dtype}})}var Nb={kernelName:di,backendName:"cpu",kernelFunc:$s};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function wb(r){let{inputs:t,backend:e}=r,{x:o}=t;if(o.dtype==="string")throw new Error("onesLike is not supported for string tensors");if(o.dtype==="complex64"){let n=Ve({inputs:{input:o},backend:e}),s=wb({inputs:{x:n},backend:e}),a=ur({inputs:{input:o},backend:e}),i=$s({inputs:{x:a},backend:e}),p=Ut({inputs:{real:s,imag:i},backend:e});return e.disposeIntermediateTensorInfo(n),e.disposeIntermediateTensorInfo(s),e.disposeIntermediateTensorInfo(a),e.disposeIntermediateTensorInfo(i),p}else return As({backend:e,attrs:{shape:o.shape,value:1,dtype:o.dtype}})}var Tb={kernelName:Da,backendName:"cpu",kernelFunc:wb};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function Hl(r){let{inputs:t,backend:e,attrs:o}=r,{axis:n}=o;if(t.length===1)return tn({inputs:{input:t[0]},backend:e,attrs:{dim:n}});let s=t[0].shape,a=t[0].dtype;t.forEach(l=>{w.assertShapesMatch(s,l.shape,"All tensors passed to stack must have matching shapes"),w.assert(a===l.dtype,()=>"All tensors passed to stack must have matching dtypes")});let i=[],p=t.map(l=>{let u=tn({inputs:{input:l},backend:e,attrs:{dim:n}});return i.push(u),u}),c=Ur({inputs:p,backend:e,attrs:{axis:n}});return i.forEach(l=>e.disposeIntermediateTensorInfo(l)),c}var Sb={kernelName:_a,backendName:"cpu",kernelFunc:Hl};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function SA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{paddings:s,constantValue:a}=o;P(n,"pad");let i=s.map((k,I)=>k[0]+n.shape[I]+k[1]),p=s.map(k=>k[0]),c=e.data.get(n.dataId).values,l=w.sizeFromShape(n.shape),u=n.shape.length,m=w.computeStrides(n.shape),f=w.sizeFromShape(i),h=i.length,x=w.computeStrides(i),d=w.getTypedArrayFromDType(n.dtype,f);a!==0&&d.fill(a);for(let k=0;k<l;k++){let v=w.indexToLoc(k,u,m).map((A,$)=>A+p[$]),E=w.locToIndex(v,h,x);d[E]=c[k]}return{dataId:e.write(d,i,n.dtype),shape:i,dtype:n.dtype}}var Vp={kernelName:Oa,backendName:"cpu",kernelFunc:SA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var IA=mt((r,t)=>Math.pow(r,t)),kA=xt("Pow",IA),Ib={kernelName:"Pow",backendName:"cpu",kernelFunc:kA};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function vA(r){let{inputs:t,backend:e,attrs:o}=r,{paramsNestedSplits:n,paramsDenseValues:s,indices:a}=t,{outputRaggedRank:i}=o,p=n.map(b=>e.data.get(b.dataId).values),c=n.map(b=>b.shape),l=e.data.get(s.dataId).values,u=e.data.get(a.dataId).values,[m,f,h]=cy(p,c,l,s.shape,s.dtype,u,a.shape,i),x=m.map(b=>e.makeTensorInfo([b.length],"int32",b)),d=e.makeTensorInfo(h,s.dtype,f);return x.concat([d])}var kb={kernelName:Pa,backendName:"cpu",kernelFunc:vA};/**
 * @license
 * Copyright 2022 Google LLC.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function EA(r){let{inputs:t,backend:e}=r,{starts:o,limits:n,deltas:s}=t,a=e.data.get(o.dataId).values,i=e.data.get(n.dataId).values,p=e.data.get(s.dataId).values,[c,l]=uy(a,o.shape,o.dtype,i,n.shape,p,s.shape),u=e.makeTensorInfo([c.length],"int32",c),m=e.makeTensorInfo([l.length],o.dtype,l);return[u,m]}var vb={kernelName:Ba,backendName:"cpu",kernelFunc:EA};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function AA(r){let{inputs:t,backend:e,attrs:o}=r,{shape:n,values:s,defaultValue:a,rowPartitionTensors:i}=t,{rowPartitionTypes:p}=o,c=e.data.get(n.dataId).values,l=e.data.get(s.dataId).values,u=e.data.get(a.dataId).values,m=i.map(d=>e.data.get(d.dataId).values),f=i.map(d=>d.shape),[h,x]=dy(c,n.shape,l,s.shape,s.dtype,u,a.shape,m,f,p);return e.makeTensorInfo(h,s.dtype,x)}var Eb={kernelName:Va,backendName:"cpu",kernelFunc:AA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function $A(r){let{backend:t,attrs:e}=r,{start:o,stop:n,dtype:s,step:a}=e,i=hy(o,n,a,s);return t.makeTensorInfo([i.length],s,i)}var Ab={kernelName:za,backendName:"cpu",kernelFunc:$A};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var CA=ot(Ln,r=>1/r),$b={kernelName:Ln,backendName:"cpu",kernelFunc:CA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function DA(r){let{inputs:t,backend:e,attrs:o}=r,{images:n}=t,{alignCorners:s,halfPixelCenters:a,size:i}=o;P(n,"resizeBilinear");let p=w.computeStrides(n.shape),[c,l]=i,[u,m,f,h]=n.shape,x=e.data.get(n.dataId).values,d=new Float32Array(w.sizeFromShape([u,c,l,h])),b=[s&&c>1?m-1:m,s&&l>1?f-1:f],k=[s&&c>1?c-1:c,s&&l>1?l-1:l],I=0,v=b[0]/k[0],E=b[1]/k[1];for(let A=0;A<u;A++)for(let $=0;$<c;$++){let D;a?D=v*($+.5)-.5:D=v*$;let _=Math.max(0,Math.floor(D)),O=D-_,R=Math.min(m-1,Math.ceil(D)),z=A*p[0]+_*p[1],M=A*p[0]+R*p[1];for(let V=0;V<l;V++){let B;a?B=E*(V+.5)-.5:B=E*V;let L=Math.max(0,Math.floor(B)),q=B-L,G=Math.min(f-1,Math.ceil(B)),W=z+L*p[2],U=M+L*p[2],K=z+G*p[2],Z=M+G*p[2];for(let j=0;j<h;j++){let J=x[W+j],X=x[U+j],tt=x[K+j],nt=x[Z+j],pt=J+(tt-J)*q,it=X+(nt-X)*q,dt=pt+(it-pt)*O;d[I++]=dt}}}return e.makeTensorInfo([u,c,l,h],"float32",d)}var Cb={kernelName:qa,backendName:"cpu",kernelFunc:DA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function FA(r){let{inputs:t,backend:e,attrs:o}=r,{images:n,dy:s}=t,{alignCorners:a}=o;P([s,n],"resizeBilinearGrad");let i=w.computeStrides(n.shape),[p,c,l,u]=n.shape,[,m,f]=s.shape,h=new Float32Array(p*c*l*u),x=[a&&m>1?c-1:c,a&&f>1?l-1:l],d=[a&&m>1?m-1:m,a&&f>1?f-1:f],b=x[0]/d[0],k=x[1]/d[1],I=e.data.get(s.dataId).values,v=0;for(let E=0;E<p;E++){let A=E*i[0];for(let $=0;$<m;$++){let D=$*b,_=Math.floor(D),O=Math.min(Math.ceil(D),c-1),R=A+_*i[1],z=A+O*i[1],M=D-_,V=1-M;for(let B=0;B<f;B++){let L=B*k,q=Math.floor(L),G=Math.min(Math.ceil(L),l-1),W=L-q,U=1-W,K=R+q*i[2],Z=R+G*i[2],j=z+q*i[2],J=z+G*i[2],X=V*U,tt=V*W,nt=M*U,pt=M*W;for(let it=0;it<u;it++){let dt=I[v++];h[K+it]+=dt*X,h[Z+it]+=dt*tt,h[j+it]+=dt*nt,h[J+it]+=dt*pt}}}}return e.makeTensorInfo([p,l,c,u],"float32",h)}var Db={kernelName:Fu,backendName:"cpu",kernelFunc:FA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function _A(r){let{inputs:t,backend:e,attrs:o}=r,{images:n}=t,{alignCorners:s,halfPixelCenters:a,size:i}=o;P(n,"resizeNearestNeighbor");let p=w.computeStrides(n.shape),[c,l]=i,[u,m,f,h]=n.shape,x=e.data.get(n.dataId).values,d=new Float32Array(u*c*l*h),b=[s&&c>1?m-1:m,s&&l>1?f-1:f],k=[s&&c>1?c-1:c,s&&l>1?l-1:l],I=b[0]/k[0],v=b[1]/k[1],E=0;for(let A=0;A<u;A++){let $=A*p[0];for(let D=0;D<c;D++){let _=a?I*(D+.5):I*D,O=Math.min(m-1,s?Math.round(_):Math.floor(_));a&&(O=Math.max(0,O));let R=$+O*p[1];for(let z=0;z<l;z++){let M=a?v*(z+.5):v*z,V=Math.min(f-1,s?Math.round(M):Math.floor(M));a&&(V=Math.max(0,V));let B=R+V*p[2];for(let L=0;L<h;L++){let q=x[B+L];d[E++]=q}}}}return e.makeTensorInfo([u,c,l,h],n.dtype,d)}var Fb={kernelName:Wa,backendName:"cpu",kernelFunc:_A};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function OA(r){let{inputs:t,backend:e,attrs:o}=r,{images:n,dy:s}=t,{alignCorners:a}=o;P([s,n],"resizeNearestNeighborGrad");let i=w.computeStrides(n.shape),p=w.computeStrides(s.shape),[c,l,u,m]=n.shape,[,f,h]=s.shape,x=new Float32Array(c*l*u*m),d=e.data.get(s.dataId).values,b=[a&&f>1?l-1:l,a&&h>1?u-1:u],k=[a&&f>1?f-1:f,a&&h>1?h-1:h],I=b[0]/k[0],v=b[1]/k[1],E=1/I,A=1/v,$=Math.ceil(E)*2+2,D=Math.ceil(A)*2+2;for(let _=0;_<c;_++){let O=_*i[0];for(let R=0;R<l;R++){let z=O+R*i[1],M=Math.floor(R*E),V=Math.floor(M-$/2);for(let B=0;B<u;B++){let L=z+B*i[2],q=Math.floor(B*A),G=Math.floor(q-D/2);for(let W=0;W<m;W++){let U=0;for(let K=0;K<$;K++){let Z=K+V;if(Z<0||Z>=f)continue;let j=O+Z*p[1],J=Z*I,X=Math.min(l-1,a?Math.round(J):Math.floor(J));if(R===X)for(let tt=0;tt<D;tt++){let nt=tt+G;if(nt<0||nt>=h)continue;let pt=j+nt*p[2],it=nt*v,dt=Math.min(u-1,a?Math.round(it):Math.floor(it));B===dt&&(U+=d[pt+W])}}x[L+W]=U}}}}return e.makeTensorInfo(n.shape,n.dtype,x)}var _b={kernelName:Du,backendName:"cpu",kernelFunc:OA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function RA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{dims:s}=o;P(n,"reverse");let a=n.shape.length,i=w.parseAxisParam(s,n.shape);if(a===0)return oe({inputs:{x:n},backend:e});let p=new Nt(n.shape,n.dtype),c=e.bufferSync(n);for(let l=0;l<p.size;l++){let u=p.indexToLoc(l),m=u.slice();i.forEach(f=>m[f]=n.shape[f]-1-m[f]),p.set(c.get(...m),...u)}return e.makeTensorInfo(p.shape,p.dtype,p.values)}var Ob={kernelName:Ha,backendName:"cpu",kernelFunc:RA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Rb={kernelName:hi,backendName:"cpu",kernelFunc:({inputs:r,attrs:t,backend:e})=>{let{image:o}=r,{radians:n,fillValue:s,center:a}=t,i=e,p=w.getTypedArrayFromDType(o.dtype,w.sizeFromShape(o.shape)),[c,l,u,m]=o.shape,[f,h]=C.getImageCenter(a,l,u),x=255,d=Math.sin(n),b=Math.cos(n),k=i.data.get(o.dataId).values;for(let v=0;v<c;v++){let E=v*u*l*m;for(let A=0;A<l;A++){let $=A*(u*m);for(let D=0;D<u;D++){let _=D*m;for(let O=0;O<m;O++){let R=[c,A,D,O],z=R[2],M=R[1],V=(z-f)*b-(M-h)*d,B=(z-f)*d+(M-h)*b;V=Math.round(V+f),B=Math.round(B+h);let L=s;if(typeof s!="number"&&(O===3?L=x:L=s[O]),V>=0&&V<u&&B>=0&&B<l){let G=B*(u*m),W=V*m,U=E+G+W+O;L=k[U]}let q=E+$+_+O;p[q]=L}}}}return{dataId:i.write(p,o.shape,o.dtype),shape:o.shape,dtype:o.dtype}}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var MA=ot(qn,r=>{let t=Math.floor(r);return r-t<.5?Math.floor(r):r-t>.5?Math.ceil(r):t%2===0?t:t+1}),Mb={kernelName:qn,backendName:"cpu",kernelFunc:MA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function PA(r){let{inputs:t,backend:e,attrs:o}=r,{indices:n,updates:s}=t,{shape:a}=o,{sliceRank:i,numUpdates:p,sliceSize:c,strides:l,outputSize:u}=C.calculateShapes(s,n,a),m=!0,f=e.bufferSync(n),h=e.bufferSync(s),x=Ir(f,h,a,u,c,p,i,l,0,m);return e.makeTensorInfo(a,x.dtype,x.values)}var Pb={kernelName:Ua,backendName:"cpu",kernelFunc:PA};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function BA(r,t){let e=0,o=r.length,n=0;for(;e<o;)n=Math.floor((e+o)/2),r[n]<t?e=n+1:o=n;return o}function VA(r,t){let e=0,o=r.length,n=0;for(;e<o;)n=Math.floor((e+o)/2),r[n]<=t?e=n+1:o=n;return o}function Bb(r,t,e,o,n,s){let a=w.getArrayFromDType("int32",e*n);for(let i=0;i<e;++i){let p=r.slice(i*o,(i+1)*o),c=i*n;for(let l=0;l<n;++l)a[c+l]=s==="left"?BA(p,t[l+c]):VA(p,t[l+c])}return a}/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function zA(r){let{inputs:t,backend:e,attrs:o}=r,{sortedSequence:n,values:s}=t,{side:a}=o,i=e.data.get(n.dataId).values,p=e.data.get(s.dataId).values,c=Bb(i,p,n.shape[0],n.shape[1],s.shape[1],a);return e.makeTensorInfo(s.shape,"int32",c)}var Vb={kernelName:ja,backendName:"cpu",kernelFunc:zA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function LA(r){let{inputs:t,backend:e}=r,{condition:o,t:n,e:s}=t;P([o,n,s],"select");let a=o.shape.length,i=e.data.get(o.dataId).values,p=e.data.get(n.dataId).values,c=e.data.get(s.dataId).values,l=Ae(n.dtype,s.dtype),u=w.makeZerosTypedArray(w.sizeFromShape(n.shape),l),m=0,f=a===0||a>1||n.shape.length===1?1:w.sizeFromShape(n.shape.slice(1));for(let h=0;h<i.length;h++)for(let x=0;x<f;x++)i[h]===1?u[m++]=p[h]:u[m++]=c[h];return e.makeTensorInfo(n.shape,l,u)}var zb={kernelName:Xa,backendName:"cpu",kernelFunc:LA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var GA=C.SELU_SCALEALPHA,WA=C.SELU_SCALE,qA=ot(Un,r=>r>=0?WA*r:GA*(Math.exp(r)-1)),Lb={kernelName:Un,backendName:"cpu",kernelFunc:qA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var HA=ot(jn,r=>r<0?-1:r>0?1:0),Gb={kernelName:jn,backendName:"cpu",kernelFunc:HA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var UA=ot("Sin",r=>Math.sin(r)),Wb={kernelName:"Sin",backendName:"cpu",kernelFunc:UA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var KA=ot(Kn,r=>Math.sinh(r)),qb={kernelName:Kn,backendName:"cpu",kernelFunc:KA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var jA=11920928955078125e-23,Hb=Math.log(jA)+2,XA=ot(Yn,r=>{let t=r>-Hb,e=r<Hb,o=Math.exp(r),n;return e?n=o:t?n=r:n=Math.log(1+o),n}),Ub={kernelName:Yn,backendName:"cpu",kernelFunc:XA};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function YA(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{blockShape:s,paddings:a}=o;P([n],"spaceToBatchND");let i=w.sizeFromShape(s),p=[[0,0]];p.push(...a);for(let A=1+s.length;A<n.shape.length;++A)p.push([0,0]);let c=Vp.kernelFunc({inputs:{x:n},backend:e,attrs:{paddings:p,constantValue:0}}),l=C.getReshaped(c.shape,s,i,!1),u=C.getPermuted(l.length,s.length,!1),m=C.getReshapedPermuted(c.shape,s,i,!1),x=ft({inputs:{x:c},backend:e,attrs:{shape:l}}),k=_t({inputs:{x},backend:e,attrs:{perm:u}}),E=ft({inputs:{x:k},backend:e,attrs:{shape:m}});return e.disposeIntermediateTensorInfo(c),e.disposeIntermediateTensorInfo(x),e.disposeIntermediateTensorInfo(k),E}var Kb={kernelName:Za,backendName:"cpu",kernelFunc:YA};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ZA(r){let{inputs:t,backend:e}=r,{indices:o,values:n,denseShape:s,defaultValue:a}=t;if(s.shape.length!==1)throw new Error("Dense shape must be a vector, saw:\n        ".concat(s.shape));if(o.shape.length!==2)throw new Error("Indices must be a matrix, saw:\n        ".concat(o.shape));if(n.shape.length!==1)throw new Error("Values must be a vector, saw:\n        ".concat(n.shape));if(a.shape.length!==0)throw new Error("Default value must be a scalar, saw:\n        ".concat(a.shape));let i=e.data.get(o.dataId).values,p=e.data.get(n.dataId).values,c=e.data.get(s.dataId).values,l=e.data.get(a.dataId).values[0],[u,m,f,h,x]=by(i,o.shape,o.dtype,p,n.dtype,c,l);return[e.makeTensorInfo(m,o.dtype,u),e.makeTensorInfo([m[0]],n.dtype,f),e.makeTensorInfo([h.length],"bool",new Uint8Array(h.map(d=>Number(d)))),e.makeTensorInfo([x.length],o.dtype,new Int32Array(x))]}var jb={kernelName:ti,backendName:"cpu",kernelFunc:ZA};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function JA(r){let{inputs:t,backend:e}=r,{inputIndices:o,inputShape:n,newShape:s}=t;if(o.shape.length!==2)throw new Error("Input indices should be a matrix but received shape\n        ".concat(o.shape));if(n.shape.length!==1)throw new Error("Input shape should be a vector but received shape\n        ".concat(n.shape));if(s.shape.length!==1)throw new Error("Target shape should be a vector but received shape ".concat(s.shape));let a=Array.from(e.data.get(n.dataId).values),i=e.data.get(o.dataId).values,p=Array.from(e.data.get(s.dataId).values),[c,l,u]=Ny(i,o.shape,o.dtype,a,p);return[e.makeTensorInfo(l,o.dtype,c),e.makeTensorInfo([u.length],s.dtype,new Int32Array(u))]}var Xb={kernelName:ei,backendName:"cpu",kernelFunc:JA};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function QA(r){let{inputs:t,backend:e}=r,{data:o,indices:n,segmentIds:s}=t;if(o.shape.length<1)throw new Error("Data should be at least 1 dimensional but received scalar");if(n.shape.length!==1)throw new Error("Indices should be a vector but received shape\n          ".concat(n.shape));if(s.shape.length!==1)throw new Error("Segment ids should be a vector but received shape\n          ".concat(s.shape));if(n.shape[0]!==s.shape[0])throw new Error("segmentIds and indices should have same size.");let a=e.data.get(o.dataId).values,i=e.data.get(n.dataId).values,p=e.data.get(s.dataId).values,[c,l]=Rp(a,o.shape,o.dtype,i,p,!0);return e.makeTensorInfo(l,o.dtype,c)}var Yb={kernelName:ri,backendName:"cpu",kernelFunc:QA};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function t$(r){let{inputs:t,backend:e}=r,{data:o,indices:n,segmentIds:s}=t;if(o.shape.length<1)throw new Error("Data should be at least 1 dimensional but received scalar");if(n.shape.length!==1)throw new Error("Indices should be a vector but received shape\n         ".concat(n.shape));if(s.shape.length!==1)throw new Error("Segment ids should be a vector but received shape\n         ".concat(s.shape));if(n.shape[0]!==s.shape[0])throw new Error("segmentIds and indices should have same size.");let a=e.data.get(o.dataId).values,i=e.data.get(n.dataId).values,p=e.data.get(s.dataId).values,[c,l]=Rp(a,o.shape,o.dtype,i,p);return e.makeTensorInfo(l,o.dtype,c)}var Zb={kernelName:oi,backendName:"cpu",kernelFunc:t$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function e$(r){let{inputs:t,backend:e,attrs:o}=r,{sparseIndices:n,sparseValues:s,defaultValue:a}=t,{outputShape:i}=o,{sliceRank:p,numUpdates:c,sliceSize:l,strides:u,outputSize:m}=C.calculateShapes(s,n,i),f=!1,h=e.bufferSync(n),x;switch(s.dtype){case"bool":{let d=e.bufferSync(s),b=!!e.data.get(a.dataId).values[0];x=Ir(h,d,i,m,l,c,p,u,b,f);break}case"float32":{let d=e.bufferSync(s),b=e.data.get(a.dataId).values[0];x=Ir(h,d,i,m,l,c,p,u,b,f);break}case"int32":{let d=e.bufferSync(s),b=e.data.get(a.dataId).values[0];x=Ir(h,d,i,m,l,c,p,u,b,f);break}case"string":{let d=e.bufferSync(s),b=w.decodeString(e.data.get(a.dataId).values[0]);x=Ir(h,d,i,m,l,c,p,u,b,f);break}default:throw new Error("Unsupported type ".concat(s.dtype))}return e.makeTensorInfo(i,x.dtype,x.values)}var Jb={kernelName:ni,backendName:"cpu",kernelFunc:e$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function r$(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{numOrSizeSplits:s,axis:a}=o,i=w.parseAxisParam(a,n.shape)[0],p=C.prepareSplitSize(n,s,i),c=new Array(n.shape.length).fill(0),l=n.shape.slice();return p.map(u=>{let m=[...l];m[i]=u;let f=Ge({inputs:{x:n},backend:e,attrs:{begin:c,size:m}});return c[i]+=u,f})}var Qb={kernelName:Ja,backendName:"cpu",kernelFunc:r$};/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var t0={kernelName:_u,backendName:"cpu",kernelFunc:({inputs:r,backend:t})=>{let{x:e}=r,o=t;P(e,"square");let n=o.data.get(e.dataId).values,s=new Float32Array(n.length);for(let i=0;i<n.length;++i){let p=n[i];s[i]=p*p}return{dataId:o.write(s,e.shape,e.dtype),shape:e.shape,dtype:e.dtype}}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var o$=ot(es,(r,t)=>{let e=t;return isNaN(r)?NaN:r>0?1:e.alpha}),e0={kernelName:es,backendName:"cpu",kernelFunc:o$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function n$(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{begin:s,end:a,strides:i,beginMask:p,endMask:c,ellipsisMask:l,newAxisMask:u,shrinkAxisMask:m}=o;P(n,"stridedSlice");let{finalShapeSparse:f,finalShape:h,isIdentity:x,sliceDim0:d,isSimpleSlice:b,begin:k,end:I,strides:v}=Be.sliceInfo(n.shape,s,a,i,p,c,l,u,m),E;if(x)E=ft({inputs:{x:n},backend:e,attrs:{shape:h}});else if(d||b){w.assert(n.shape.length>=1,()=>"Input must have rank at least 1, got: ".concat(n.shape.length));let A=Be.computeOutShape(k,I,v),$=Ge({inputs:{x:n},backend:e,attrs:{begin:k,size:A}});E=ft({inputs:{x:$},backend:e,attrs:{shape:h}}),e.disposeIntermediateTensorInfo($)}else{let A=e.bufferSync(n),$=Iy(f,A,v,k);E=e.makeTensorInfo(h,$.dtype,$.values)}return E}var r0={kernelName:si,backendName:"cpu",kernelFunc:n$};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function s$(r){let{inputs:t,backend:e,attrs:o}=r,{separator:n,nGramWidths:s,leftPad:a,rightPad:i,padWidth:p,preserveShortSequences:c}=o,{data:l,dataSplits:u}=t,m=e.data.get(l.dataId).values,f=e.data.get(u.dataId).values,[h,x]=ky(m,f,n,s,a,i,p,c);return[e.makeTensorInfo([h.length],"string",h),e.makeTensorInfo(u.shape,"int32",x)]}var o0={kernelName:ai,backendName:"cpu",kernelFunc:s$};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function a$(r){let{inputs:t,backend:e,attrs:o}=r,{skipEmpty:n}=o,{input:s,delimiter:a}=t;if(s.dtype!=="string")throw new Error("Input must be of datatype string");if(s.shape.length!==1)throw new Error("Input must be a vector, got shape: ".concat(s.shape));if(a.shape.length!==0)throw new Error("Delimiter must be a scalar, got shape: ".concat(a.shape));let i=e.data.get(s.dataId).values,p=e.data.get(a.dataId).values[0],[c,l,u]=vy(i,p,n),m=l.length;return[e.makeTensorInfo([m,2],"int32",c),e.makeTensorInfo([m],"string",l),e.makeTensorInfo([2],"int32",new Int32Array(u))]}var n0={kernelName:ii,backendName:"cpu",kernelFunc:a$};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function i$(r){let{inputs:t,backend:e,attrs:o}=r,{numBuckets:n}=o,{input:s}=t;if(s.dtype!=="string")throw new Error("Input must be of datatype string");if(n<=0)throw new Error("Number of buckets must be at least 1");let a=e.data.get(s.dataId).values,i=Ey(a,n);return e.makeTensorInfo(s.shape,"int32",i)}var s0={kernelName:pi,backendName:"cpu",kernelFunc:i$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var p$=ot("Tan",r=>Math.tan(r)),a0={kernelName:"Tan",backendName:"cpu",kernelFunc:p$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var c$=ot(ts,r=>Math.tanh(r)),i0={kernelName:ts,backendName:"cpu",kernelFunc:c$};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function l$(r){let{inputs:t,backend:e}=r,{tensor:o,indices:n,updates:s}=t,{sliceRank:a,numUpdates:i,sliceSize:p,strides:c,outputSize:l}=C.calculateShapes(s,n,o.shape),u=!1,m=e.bufferSync(n),f=e.bufferSync(s),h=e.bufferSync(o),x=Ir(m,f,o.shape,l,p,i,a,c,h,u);return e.makeTensorInfo(o.shape,x.dtype,x.values)}var p0={kernelName:Ka,backendName:"cpu",kernelFunc:l$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function u$(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{reps:s}=o;P(n,"tile");let a=$y(e.bufferSync(n),s);return e.makeTensorInfo(a.shape,a.dtype,a.values)}var c0={kernelName:Do,backendName:"cpu",kernelFunc:u$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function m$(r){let{inputs:t,backend:e,attrs:o}=r,{x:n}=t,{k:s,sorted:a}=o;P(n,"topk");let i=e.data.get(n.dataId).values,[p,c]=Dy(i,n.shape,n.dtype,s,a);return[e.makeTensorInfo(p.shape,p.dtype,p.values),e.makeTensorInfo(c.shape,c.dtype,c.values)]}var l0={kernelName:ci,backendName:"cpu",kernelFunc:m$};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function f$(r){let{inputs:t,attrs:e,backend:o}=r,{image:n,transforms:s}=t,{interpolation:a,fillMode:i,fillValue:p,outputShape:c}=e,[l,u,m,f]=n.shape,[h,x]=c??[u,m],d=[l,h,x,f],b=w.computeStrides(n.shape),k=b[0],I=b[1],v=b[2],E=w.computeStrides(d),A=E[0],$=E[1],D=E[2],_=w.getTypedArrayFromDType(n.dtype,w.sizeFromShape(d));_.fill(p);let O=o.data.get(n.dataId).values,R=o.data.get(s.dataId).values;for(let M=0;M<l;++M){let V=s.shape[0]===1?R:R.subarray(M*8,M*8+8);for(let B=0;B<h;++B)for(let L=0;L<x;++L)for(let q=0;q<f;++q){let G,W=V[6]*L+V[7]*B+1;if(W===0)continue;let U=(V[0]*L+V[1]*B+V[2])/W,K=(V[3]*L+V[4]*B+V[5])/W,Z=u0(U,m,i),j=u0(K,u,i);switch(a){case"nearest":G=x$(O,u,m,k,I,v,M,j,Z,q,p);break;case"bilinear":G=b$(O,u,m,k,I,v,M,j,Z,q,p);break;default:throw new Error("Error in Transform: Expect 'nearest' or "+"'bilinear', but got ".concat(a))}let J=M*A+B*$+L*D+q;_[J]=G}return o.makeTensorInfo(d,n.dtype,_)}return{dataId:o.write(_,d,n.dtype),shape:n.shape,dtype:n.dtype}}var m0={kernelName:li,backendName:"cpu",kernelFunc:f$};function u0(r,t,e){switch(e){case"reflect":return d$(r,t);case"wrap":return h$(r,t);case"nearest":return y$(r,t);case"constant":default:return g$(r,t)}}function d$(r,t){let e=r;if(e<0)if(t<=1)e=0;else{let o=2*t;e<o&&(e=o*Math.trunc(-e/o)+e),e=e<-t?e+o:-e-1}else if(e>t-1)if(t<=1)e=0;else{let o=2*t;e-=o*Math.trunc(e/o),e>=t&&(e=o-e-1)}return w.clamp(0,e,t-1)}function h$(r,t){let e=r;if(e<0)if(t<=1)e=0;else{let o=t-1;e+=t*(Math.trunc(-e/o)+1)}else if(e>t-1)if(t<=1)e=0;else{let o=t-1;e-=t*Math.trunc(e/o)}return w.clamp(0,e,t-1)}function g$(r,t){return r}function y$(r,t){return w.clamp(0,r,t-1)}function Cs(r,t,e,o,n,s,a,i,p,c,l){let u=a*o+i*n+p*s+c;return 0<=i&&i<t&&0<=p&&p<e?r[u]:l}function x$(r,t,e,o,n,s,a,i,p,c,l){let u=Math.round(i),m=Math.round(p);return Cs(r,t,e,o,n,s,a,u,m,c,l)}function b$(r,t,e,o,n,s,a,i,p,c,l){let u=Math.floor(i),m=Math.floor(p),f=u+1,h=m+1,x=(h-p)*Cs(r,t,e,o,n,s,a,u,m,c,l)+(p-m)*Cs(r,t,e,o,n,s,a,u,h,c,l),d=(h-p)*Cs(r,t,e,o,n,s,a,f,m,c,l)+(p-m)*Cs(r,t,e,o,n,s,a,f,h,c,l);return(f-i)*x+(i-u)*d}/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the License);
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function N$(r){let{inputs:t,attrs:e,backend:o}=r,{axis:n}=e,{x:s}=t;P(s,"unique");let a=o.data.get(s.dataId).values,{outputValues:i,outputShape:p,indices:c}=Fy(a,n,s.shape,s.dtype);return[o.makeTensorInfo(p,s.dtype,i),o.makeTensorInfo([c.length],"int32",c)]}var f0={kernelName:ui,backendName:"cpu",kernelFunc:N$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function w$(r){let{inputs:t,backend:e,attrs:o}=r,{value:n}=t,{axis:s}=o;s<0&&(s+=n.shape.length);let a=n.shape.length,i=n.shape[s],p=new Array(a-1),c=0;for(let f=0;f<a;f++)f!==s&&(p[c++]=n.shape[f]);let l=new Array(a).fill(0),u=n.shape.slice();u[s]=1;let m=new Array(i);for(let f=0;f<m.length;f++){l[s]=f;let h=Ge({inputs:{x:n},backend:e,attrs:{begin:l,size:u}});m[f]=ft({inputs:{x:h},backend:e,attrs:{shape:p}}),e.disposeIntermediateTensorInfo(h)}return m}var d0={kernelName:mi,backendName:"cpu",kernelFunc:w$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function T$(r){let{inputs:t,backend:e,attrs:o}=r,{x:n,segmentIds:s}=t,{numSegments:a}=o;P(n,"unsortedSegmentSum");let i=n.shape.length,p=s.shape.length,c=[],l=[],u=i-p,m=s;for(let h=0;h<u;++h){let x=tn({inputs:{input:m},backend:e,attrs:{dim:h+1}});m=x,l.push(x)}for(let h=0;h<a;++h){let x=w.createScalarValue(h,"int32"),d=e.makeTensorInfo([],"int32",x),b=Al({inputs:{a:d,b:m},backend:e}),k=ze({inputs:{x:b},backend:e,attrs:{dtype:"float32"}}),I=wo({inputs:{a:k,b:n},backend:e}),v=kr({inputs:{x:I},backend:e,attrs:{axis:0,keepDims:!1}});c.push(v),l.push(d),l.push(b),l.push(k),l.push(I),l.push(v)}let f=Hl({inputs:c,backend:e,attrs:{axis:0}});return l.forEach(h=>e.disposeIntermediateTensorInfo(h)),f}var h0={kernelName:fi,backendName:"cpu",kernelFunc:T$};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var S$=[zy,Dg,Ly,Gy,Mg,Wy,qy,Hy,Uy,Ky,jy,Xy,Yy,Zy,Jy,tx,ex,rx,ox,Vy,nx,sx,ax,Bg,ix,Rg,Vg,px,Fg,cx,ux,mx,fx,dx,hx,gx,yx,xx,bx,Nx,wx,Tx,Sx,Ix,kx,vx,Ex,Ax,$x,Cx,Dx,Fx,Ox,_y,Rx,Lg,Mx,Gg,Px,Wg,Bx,Vx,zx,qg,Hg,Lx,Gx,Wx,qx,jg,Xg,_g,Hx,lx,Ux,Kx,jx,Oy,Yg,Zg,Xx,Qg,Yx,Zx,Jx,Qx,tb,eb,rb,ey,ob,nb,sb,ab,pb,cb,lb,ry,ub,mb,hb,oy,ny,gb,yb,xb,sy,bb,Tb,Sb,Vp,Ib,Ry,iy,kb,vb,Eb,Ab,Og,Es,$b,My,Py,By,Cb,Db,Fb,_b,Ob,Rb,Mb,gy,Pb,Vb,zb,Lb,yy,Gb,Wb,qb,xy,fb,Ub,Kb,jb,Xb,Yb,Zb,Jb,Qb,wy,t0,Ty,Sy,e0,r0,o0,n0,s0,Ay,_x,a0,i0,p0,c0,l0,m0,ay,f0,d0,h0,Nb];for(let r of S$)Ru(r);/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 *//**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var I$=rt();I$.registerFlag("KEEP_INTERMEDIATE_TENSORS",()=>!1,r=>{r&&console.warn("Keep intermediate tensors is ON. This will print the values of all intermediate tensors during model inference. Not all models support this mode. For details, check e2e/benchmarks/ model_config.js. This significantly impacts performance.")});/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 *
 * =============================================================================
 */var be;(function(r){r[r.DT_INVALID=0]="DT_INVALID",r[r.DT_FLOAT=1]="DT_FLOAT",r[r.DT_DOUBLE=2]="DT_DOUBLE",r[r.DT_INT32=3]="DT_INT32",r[r.DT_UINT8=4]="DT_UINT8",r[r.DT_INT16=5]="DT_INT16",r[r.DT_INT8=6]="DT_INT8",r[r.DT_STRING=7]="DT_STRING",r[r.DT_COMPLEX64=8]="DT_COMPLEX64",r[r.DT_INT64=9]="DT_INT64",r[r.DT_BOOL=10]="DT_BOOL",r[r.DT_QINT8=11]="DT_QINT8",r[r.DT_QUINT8=12]="DT_QUINT8",r[r.DT_QINT32=13]="DT_QINT32",r[r.DT_BFLOAT16=14]="DT_BFLOAT16",r[r.DT_QINT16=15]="DT_QINT16",r[r.DT_QUINT16=16]="DT_QUINT16",r[r.DT_UINT16=17]="DT_UINT16",r[r.DT_COMPLEX128=18]="DT_COMPLEX128",r[r.DT_HALF=19]="DT_HALF",r[r.DT_RESOURCE=20]="DT_RESOURCE",r[r.DT_VARIANT=21]="DT_VARIANT",r[r.DT_UINT32=22]="DT_UINT32",r[r.DT_UINT64=23]="DT_UINT64",r[r.DT_FLOAT_REF=101]="DT_FLOAT_REF",r[r.DT_DOUBLE_REF=102]="DT_DOUBLE_REF",r[r.DT_INT32_REF=103]="DT_INT32_REF",r[r.DT_UINT8_REF=104]="DT_UINT8_REF",r[r.DT_INT16_REF=105]="DT_INT16_REF",r[r.DT_INT8_REF=106]="DT_INT8_REF",r[r.DT_STRING_REF=107]="DT_STRING_REF",r[r.DT_COMPLEX64_REF=108]="DT_COMPLEX64_REF",r[r.DT_INT64_REF=109]="DT_INT64_REF",r[r.DT_BOOL_REF=110]="DT_BOOL_REF",r[r.DT_QINT8_REF=111]="DT_QINT8_REF",r[r.DT_QUINT8_REF=112]="DT_QUINT8_REF",r[r.DT_QINT32_REF=113]="DT_QINT32_REF",r[r.DT_BFLOAT16_REF=114]="DT_BFLOAT16_REF",r[r.DT_QINT16_REF=115]="DT_QINT16_REF",r[r.DT_QUINT16_REF=116]="DT_QUINT16_REF",r[r.DT_UINT16_REF=117]="DT_UINT16_REF",r[r.DT_COMPLEX128_REF=118]="DT_COMPLEX128_REF",r[r.DT_HALF_REF=119]="DT_HALF_REF",r[r.DT_RESOURCE_REF=120]="DT_RESOURCE_REF",r[r.DT_VARIANT_REF=121]="DT_VARIANT_REF",r[r.DT_UINT32_REF=122]="DT_UINT32_REF",r[r.DT_UINT64_REF=123]="DT_UINT64_REF"})(be||(be={}));var g0;(function(r){let t;(function(e){e[e.LEGACY=0]="LEGACY",e[e.V1=1]="V1",e[e.V2=2]="V2"})(t=r.CheckpointFormatVersion||(r.CheckpointFormatVersion={}))})(g0||(g0={}));/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var v$={};function zp(r){return v$[r]}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function g(r,t,e,o,n){let s=t.inputParams[r];if(s&&s.inputIndexStart!==void 0){let i=s.inputIndexStart,p=s.inputIndexEnd===0?void 0:s.inputIndexEnd===void 0?i+1:s.inputIndexEnd,c=i<0?t.inputNames.length+i:i;if(s.type==="tensor")return qt(t.inputNames[c],e,o,n);if(s.type==="tensors"){let m=t.inputs.slice(i,p);return t.inputNames.slice(i,p).filter((h,x)=>{var d;return((d=m[x])===null||d===void 0?void 0:d.op)!=="NoOp"}).map(h=>qt(h,e,o,n))}let l=qt(t.inputNames[c],e,o,n),u=l.dataSync();return s.type==="number"?u[0]:w.toNestedArray(l.shape,u)}let a=t.attrParams[r];return a&&a.value}function qt(r,t,e,o){let[n,s]=le(r,e);if(o!=null){let i=o.getHashTableHandleByName(n);if(i!=null)return i}let a=e.currentContextIds.find(i=>!!t[Lp(n,i)]);return a!==void 0?t[Lp(n,a)][s]:void 0}function Ul(r,t,e){return t[Lp(r,e.currentContextId)]}function je(r,t){let[e,o,n]=le(r,t);return[Lp(e,t&&t.currentContextId),o,n]}function Lp(r,t){return t?"".concat(r,"-").concat(t):r}function le(r,t){if(r==="")return["",0,void 0];let e=t!=null&&t.parseNodeNameCache!=null;if(e){let s=t.parseNodeNameCache.get(r);if(s!=null)return s}let o=r.split(":"),n;if(o.length===1)n=[r,0,void 0];else{let s=o[0],a=o.length===3?o[1]:void 0,i=Number(o[o.length-1]);n=[s,i,a]}return e&&t.parseNodeNameCache.set(r,n),n}function Ds(r,t,e){let o=g("pad",r,t,e);if(o==="explicit"){o=g("explicitPaddings",r,t,e);let n=[[0,0],[0,0],[0,0],[0,0]];for(let s=0;s<4;s++)n[s][0]=o[s*2],n[s][1]=o[s*2+1];return n}return o}function Xe(r){return r.kept?r:Ie(r)}var Kl={};Et(Kl,{json:()=>E$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var E$=[{tfOpName:"Add",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"AddV2",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"AddN",category:"arithmetic",inputs:[{start:0,end:0,name:"tensors",type:"tensors"}]},{tfOpName:"BiasAdd",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0}]},{tfOpName:"Sub",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"RealDiv",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Div",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"DivNoNan",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"FloorDiv",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Mul",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Maximum",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Minimum",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Pow",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"SquaredDifference",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Mod",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"FloorMod",category:"arithmetic",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]}];var jl={};Et(jl,{json:()=>A$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var A$=[{tfOpName:"Abs",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Acos",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Asin",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Atan",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Atan2",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"y",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Ceil",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"ClipByValue",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"clipValueMin",type:"number"},{start:2,name:"clipValueMax",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Complex",category:"basic_math",inputs:[{start:0,name:"real",type:"tensor"},{start:1,name:"imag",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"ComplexAbs",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Cos",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Cosh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Elu",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Exp",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Floor",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Log",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Imag",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"Tout",name:"outputType",type:"dtype",notSupported:!0}]},{tfOpName:"Neg",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Real",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"Tout",name:"outputType",type:"dtype",notSupported:!0}]},{tfOpName:"Prelu",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"alpha",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Relu",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Relu6",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Selu",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Sigmoid",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Sin",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Sinh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Sqrt",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Rsqrt",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Square",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Tan",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Tanh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Sign",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Round",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Expm1",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Log1p",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Reciprocal",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Softplus",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Asinh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Acosh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Atanh",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Erf",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"LeakyRelu",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"alpha",name:"alpha",type:"number",defaultValue:.2},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"IsNan",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"IsFinite",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"IsInf",category:"basic_math",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]}];var Xl={};Et(Xl,{json:()=>$$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var $$=[{tfOpName:"EmptyTensorList",category:"control",inputs:[{start:0,name:"elementShape",type:"shape"},{start:1,name:"maxNumElements",type:"number"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"LoopCond",category:"control",inputs:[{start:0,name:"pred",type:"tensor"}]},{tfOpName:"Switch",category:"control",inputs:[{start:0,name:"data",type:"tensor"},{start:1,name:"pred",type:"tensor"}]},{tfOpName:"Merge",category:"control",inputs:[{start:0,end:0,name:"tensors",type:"tensors"}]},{tfOpName:"Enter",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"frame_name",name:"frameName",type:"string"},{tfName:"is_constant",name:"isConstant",type:"bool"}]},{tfOpName:"Exit",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"NextIteration",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"TensorArrayV3",category:"control",inputs:[{start:0,name:"size",type:"number"}],attrs:[{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"element_shape",name:"elementShape",type:"shape"},{tfName:"dynamic_size",name:"dynamicSize",type:"bool"},{tfName:"clear_after_read",name:"clearAfterRead",type:"bool"},{tfName:"identical_element_shapes",name:"identicalElementShapes",type:"bool"},{tfName:"tensor_array_name",name:"name",type:"string"}]},{tfOpName:"TensorArrayWriteV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"index",type:"number"},{start:2,name:"tensor",type:"tensor"},{start:3,name:"flowIn",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"TensorArrayReadV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"index",type:"number"},{start:2,name:"flowIn",type:"number"}],attrs:[{tfName:"dtype",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"TensorArrayGatherV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"indices",type:"number[]"},{start:2,name:"flowIn",type:"number"}],attrs:[{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"element_shape",name:"elementShape",type:"shape"}]},{tfOpName:"TensorArrayScatterV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"indices",type:"number[]"},{start:2,name:"tensor",type:"tensor"},{start:3,name:"flowIn",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"TensorArrayConcatV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"flowIn",type:"number"}],attrs:[{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"element_shape_except0",name:"elementShapeExcept0",type:"shape",notSupported:!0}]},{tfOpName:"TensorArraySplitV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"tensor",type:"tensor"},{start:2,name:"lengths",type:"number[]"},{start:3,name:"flowIn",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"TensorArraySizeV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"},{start:1,name:"flowIn",type:"number"}]},{tfOpName:"TensorArrayCloseV3",category:"control",inputs:[{start:0,name:"tensorArrayId",type:"tensor"}]},{tfOpName:"StatelessIf",category:"control",inputs:[{start:0,name:"cond",type:"tensor"},{start:1,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"then_branch",name:"thenBranch",type:"func"},{tfName:"else_branch",name:"elseBranch",type:"func"}]},{tfOpName:"If",category:"control",inputs:[{start:0,name:"cond",type:"tensor"},{start:1,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"then_branch",name:"thenBranch",type:"func"},{tfName:"else_branch",name:"elseBranch",type:"func"}]},{tfOpName:"StatelessWhile",category:"control",inputs:[{start:0,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"cond",name:"cond",type:"func"},{tfName:"body",name:"body",type:"func"}]},{tfOpName:"While",category:"control",inputs:[{start:0,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"cond",name:"cond",type:"func"},{tfName:"body",name:"body",type:"func"}]},{tfOpName:"TensorListScatter",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"},{start:1,name:"indices",type:"number[]"},{start:2,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListScatterV2",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"},{start:1,name:"indices",type:"number[]"},{start:2,name:"elementShape",type:"shape"},{start:3,name:"numElements",type:"number"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListGather",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"indices",type:"number[]"},{start:2,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListGetItem",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"index",type:"number"},{start:2,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListSetItem",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"index",type:"number"},{start:2,name:"tensor",type:"tensor"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListReserve",category:"control",inputs:[{start:0,name:"elementShape",type:"shape"},{start:1,name:"numElements",type:"number"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListFromTensor",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"},{start:1,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListStack",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"},{tfName:"num_elements",name:"numElements",type:"dtype"}]},{tfOpName:"TensorListSplit",category:"control",inputs:[{start:0,name:"tensor",type:"tensor"},{start:1,name:"elementShape",type:"shape"},{start:2,name:"lengths",type:"number[]"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListConcat",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"}],attrs:[{tfName:"element_shape",name:"elementShape",type:"shape"},{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListConcatV2",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"}],attrs:[{tfName:"element_shape",name:"elementShape",type:"shape"},{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListPopBack",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"elementShape",type:"shape"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListPushBack",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"tensor",type:"tensor"}],attrs:[{tfName:"element_dtype",name:"elementDType",type:"dtype"}]},{tfOpName:"TensorListLength",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"}]},{tfOpName:"TensorListResize",category:"control",inputs:[{start:0,name:"tensorListId",type:"tensor"},{start:1,name:"size",type:"number"}]}];var Yl={};Et(Yl,{json:()=>C$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var C$=[{tfOpName:"AvgPool",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0},{tfName:"ksize",name:"kernelSize",type:"number[]"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"MaxPool",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0},{tfName:"ksize",name:"kernelSize",type:"number[]"},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[],notSupported:!0},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"MaxPoolWithArgmax",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"ksize",name:"kernelSize",type:"number[]"},{tfName:"include_batch_in_index",name:"includeBatchInIndex",type:"bool"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"AvgPool3D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0},{tfName:"ksize",name:"kernelSize",type:"number[]"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"MaxPool3D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0},{tfName:"ksize",name:"kernelSize",type:"number[]"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Conv1D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"stride",name:"stride",type:"number"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NWC"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"dilation",name:"dilation",type:"number",defaultValue:1}]},{tfOpName:"Conv2D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"useCudnnOnGpu",name:"useCudnnOnGpu",type:"bool"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]},{tfName:"dilations",name:"dilations",type:"number[]"}]},{tfOpName:"_FusedConv2D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"},{start:2,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"num_args",name:"numArgs",type:"number"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]},{tfName:"use_cudnn_on_gpu",name:"useCudnnOnGpu",type:"bool",defaultValue:!0},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"dilations",name:"dilations",type:"number[]",defaultValue:[1,1,1,1]},{tfName:"fused_ops",name:"fusedOps",type:"string[]",defaultValue:[]},{tfName:"epsilon",name:"epsilon",type:"number",defaultValue:1e-4},{tfName:"leakyrelu_alpha",name:"leakyreluAlpha",type:"number",defaultValue:.2}]},{tfOpName:"Conv2DBackpropInput",category:"convolution",inputs:[{start:2,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"},{start:0,name:"outputShape",type:"number[]"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]},{tfName:"dilations",name:"dilations",type:"number[]",notSupported:!0}]},{tfOpName:"DepthwiseConv2d",category:"convolution",inputs:[{start:0,name:"input",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]},{tfName:"dilations",name:"dilations",type:"number[]"}]},{tfOpName:"DepthwiseConv2dNative",category:"convolution",inputs:[{start:0,name:"input",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]},{tfName:"dilations",name:"dilations",type:"number[]"}]},{tfOpName:"FusedDepthwiseConv2dNative",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"},{start:2,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"num_args",name:"numArgs",type:"number"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"dilations",name:"dilations",type:"number[]",defaultValue:[1,1,1,1]},{tfName:"fused_ops",name:"fusedOps",type:"string[]",defaultValue:[]},{tfName:"explicit_paddings",name:"explicitPaddings",type:"number[]",defaultValue:[]}]},{tfOpName:"Conv3D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"padding",name:"pad",type:"string"},{tfName:"data_format",name:"dataFormat",type:"string",defaultValue:"NHWC"},{tfName:"dilations",name:"dilations",type:"number[]"}]},{tfOpName:"Dilation2D",category:"convolution",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"filter",type:"tensor"}],attrs:[{tfName:"strides",name:"strides",type:"number[]"},{tfName:"rates",name:"dilations",type:"number[]"},{tfName:"padding",name:"pad",type:"string"}]}];var Zl={};Et(Zl,{json:()=>D$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var D$=[{tfOpName:"Fill",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"},{start:1,name:"value",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"LinSpace",category:"creation",inputs:[{start:0,name:"start",type:"number"},{start:1,name:"stop",type:"number"},{start:2,name:"num",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"OneHot",category:"creation",inputs:[{start:0,name:"indices",type:"tensor"},{start:1,name:"depth",type:"number"},{start:2,name:"onValue",type:"number",defaultValue:1},{start:3,name:"offValue",type:"number",defaultValue:0}],attrs:[{tfName:"axis",name:"axis",type:"number",notSupported:!0},{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"Ones",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"OnesLike",category:"creation",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"dtype",name:"dtype",type:"dtype"}]},{tfOpName:"RandomStandardNormal",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"seed",name:"seed",type:"number",defaultValue:0},{tfName:"seed2",name:"seed2",type:"number",defaultValue:0,notSupported:!0},{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"T",name:"T",type:"number",notSupported:!0}]},{tfOpName:"RandomUniform",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"minval",name:"minval",type:"number",defaultValue:0},{tfName:"maxval",name:"maxval",type:"number",defaultValue:1},{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"seed",name:"seed",type:"number",defaultValue:0},{tfName:"seed2",name:"seed2",type:"number",defaultValue:0,notSupported:!0},{tfName:"T",name:"T",type:"number",notSupported:!0}]},{tfOpName:"RandomUniformInt",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"minval",name:"minval",type:"number"},{tfName:"maxval",name:"maxval",type:"number"},{tfName:"seed",name:"seed",type:"number",defaultValue:0},{tfName:"seed2",name:"seed2",type:"number",defaultValue:0,notSupported:!0}]},{tfOpName:"Range",category:"creation",inputs:[{start:0,name:"start",type:"number"},{start:1,name:"stop",type:"number"},{start:2,name:"step",type:"number",defaultValue:0}],attrs:[{tfName:"Tidx",name:"dtype",type:"dtype"}]},{tfOpName:"TruncatedNormal",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"means",name:"mean",type:"number",defaultValue:0},{tfName:"stddev",name:"stdDev",type:"number",defaultValue:1},{tfName:"seed",name:"seed",type:"number"},{tfName:"seed2",name:"seed2",type:"number",defaultValue:0,notSupported:!0},{tfName:"dtype",name:"dtype",type:"dtype"},{tfName:"T",name:"T",type:"number",notSupported:!0}]},{tfOpName:"Zeros",category:"creation",inputs:[{start:0,name:"shape",type:"number[]"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"ZerosLike",category:"creation",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"Multinomial",category:"creation",inputs:[{start:0,name:"logits",type:"tensor"},{start:1,name:"numSamples",type:"number"}],attrs:[{tfName:"seed",name:"seed",type:"number"},{tfName:"seed2",name:"seed2",type:"number"},{tfName:"T",name:"dtype",type:"dtype"},{tfName:"output_dtype",name:"output_dtype",type:"dtype"}]}];var Jl={};Et(Jl,{json:()=>F$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var F$=[{tfOpName:"NonMaxSuppressionV2",category:"dynamic",inputs:[{start:0,name:"boxes",type:"tensor"},{start:1,name:"scores",type:"tensor"},{start:2,name:"maxOutputSize",type:"number"},{start:3,name:"iouThreshold",type:"number"}]},{tfOpName:"NonMaxSuppressionV3",category:"dynamic",inputs:[{start:0,name:"boxes",type:"tensor"},{start:1,name:"scores",type:"tensor"},{start:2,name:"maxOutputSize",type:"number"},{start:3,name:"iouThreshold",type:"number"},{start:4,name:"scoreThreshold",type:"number"}]},{tfOpName:"NonMaxSuppressionV4",category:"dynamic",inputs:[{start:0,name:"boxes",type:"tensor"},{start:1,name:"scores",type:"tensor"},{start:2,name:"maxOutputSize",type:"number"},{start:3,name:"iouThreshold",type:"number"},{start:4,name:"scoreThreshold",type:"number"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0},{tfName:"T_threshold",name:"threshold",type:"dtype",notSupported:!0},{tfName:"pad_to_max_output_size",name:"padToMaxOutputSize",type:"bool"}]},{tfOpName:"NonMaxSuppressionV5",category:"dynamic",inputs:[{start:0,name:"boxes",type:"tensor"},{start:1,name:"scores",type:"tensor"},{start:2,name:"maxOutputSize",type:"number"},{start:3,name:"iouThreshold",type:"number"},{start:4,name:"scoreThreshold",type:"number"},{start:5,name:"softNmsSigma",type:"number"}]},{tfOpName:"Where",category:"dynamic",inputs:[{start:0,name:"condition",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"ListDiff",category:"dynamic",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"y",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]}];var Ql={};Et(Ql,{json:()=>_$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var _$=[{tfOpName:"LowerBound",category:"evaluation",inputs:[{start:0,name:"sortedSequence",type:"tensor"},{start:1,name:"values",type:"tensor"}]},{tfOpName:"TopKV2",category:"evaluation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"k",type:"number"}],attrs:[{tfName:"sorted",name:"sorted",type:"bool"}]},{tfOpName:"UpperBound",category:"evaluation",inputs:[{start:0,name:"sortedSequence",type:"tensor"},{start:1,name:"values",type:"tensor"}]},{tfOpName:"Unique",category:"evaluation",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"UniqueV2",category:"evaluation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}]}];var tu={};Et(tu,{json:()=>O$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var O$=[{tfOpName:"PlaceholderWithDefault",category:"graph",inputs:[{start:0,name:"default",type:"tensor"}],attrs:[{tfName:"shape",name:"shape",type:"shape"},{tfName:"dtype",name:"dtype",type:"dtype"}]},{tfOpName:"Placeholder",category:"graph",attrs:[{tfName:"shape",name:"shape",type:"shape"},{tfName:"dtype",name:"dtype",type:"dtype"}]},{tfOpName:"Const",category:"graph"},{tfOpName:"Identity",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"IdentityN",category:"graph",inputs:[{start:0,end:0,name:"x",type:"tensors"}]},{tfOpName:"Snapshot",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"Rank",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"Size",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"Shape",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"ShapeN",category:"graph",inputs:[{start:0,end:0,name:"x",type:"tensors"}]},{tfOpName:"Print",category:"graph",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"data",type:"tensors"}],attrs:[{tfName:"message",name:"message",type:"string"},{tfName:"first_n",name:"firstN",type:"number",notSupported:!0},{tfName:"summarize",name:"summarize",type:"number",defaultValue:3}]},{tfOpName:"NoOp",category:"graph",inputs:[]},{tfOpName:"StopGradient",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"FakeQuantWithMinMaxVars",category:"graph",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"min",name:"min",type:"number"},{tfName:"max",name:"max",type:"number"}]}];var eu={};Et(eu,{json:()=>R$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var R$=[{tfOpName:"HashTable",category:"hash_table",inputs:[],attrs:[{tfName:"shared_name",name:"sharedName",type:"string"},{tfName:"use_node_name_sharing",name:"useNodeNameSharing",type:"bool"},{tfName:"key_dtype",name:"keyDType",type:"dtype"},{tfName:"value_dtype",name:"valueDType",type:"dtype"}]},{tfOpName:"HashTableV2",category:"hash_table",inputs:[],attrs:[{tfName:"shared_name",name:"sharedName",type:"string"},{tfName:"use_node_name_sharing",name:"useNodeNameSharing",type:"bool"},{tfName:"key_dtype",name:"keyDType",type:"dtype"},{tfName:"value_dtype",name:"valueDType",type:"dtype"}]},{tfOpName:"LookupTableImport",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"values",type:"tensor"}],attrs:[{tfName:"Tin",name:"tIn",type:"dtype",notSupported:!0},{tfName:"Tout",name:"tOut",type:"dtype",notSupported:!0}]},{tfOpName:"LookupTableImportV2",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"values",type:"tensor"}],attrs:[{tfName:"Tin",name:"tIn",type:"dtype",notSupported:!0},{tfName:"Tout",name:"tOut",type:"dtype",notSupported:!0}]},{tfOpName:"LookupTableFind",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"defaultValue",type:"tensor"}],attrs:[{tfName:"Tin",name:"tIn",type:"dtype",notSupported:!0},{tfName:"Tout",name:"tOut",type:"dtype",notSupported:!0}]},{tfOpName:"LookupTableFindV2",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"defaultValue",type:"tensor"}],attrs:[{tfName:"Tin",name:"tIn",type:"dtype",notSupported:!0},{tfName:"Tout",name:"tOut",type:"dtype",notSupported:!0}]},{tfOpName:"LookupTableSize",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"}]},{tfOpName:"LookupTableSizeV2",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"}]},{tfOpName:"InitializeTable",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"values",type:"tensor"}]},{tfOpName:"InitializeTableV2",category:"hash_table",inputs:[{start:0,name:"tableHandle",type:"tensor"},{start:1,name:"keys",type:"tensor"},{start:2,name:"values",type:"tensor"}]}];var ru={};Et(ru,{json:()=>M$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var M$=[{tfOpName:"ResizeBilinear",category:"image",inputs:[{start:0,name:"images",type:"tensor"},{start:1,name:"size",type:"number[]"}],attrs:[{tfName:"align_corners",name:"alignCorners",type:"bool"},{tfName:"half_pixel_centers",name:"halfPixelCenters",type:"bool"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"ResizeNearestNeighbor",category:"image",inputs:[{start:0,name:"images",type:"tensor"},{start:1,name:"size",type:"number[]"}],attrs:[{tfName:"align_corners",name:"alignCorners",type:"bool"},{tfName:"half_pixel_centers",name:"halfPixelCenters",type:"bool"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"CropAndResize",category:"image",inputs:[{start:0,name:"image",type:"tensor"},{start:1,name:"boxes",type:"tensor"},{start:2,name:"boxInd",type:"tensor"},{start:3,name:"cropSize",type:"number[]"}],attrs:[{tfName:"method",name:"method",type:"string"},{tfName:"extrapolation_value",name:"extrapolationValue",type:"number"}]},{tfOpName:"ImageProjectiveTransformV3",category:"image",inputs:[{start:0,name:"images",type:"tensor"},{start:1,name:"transforms",type:"tensor"},{start:2,name:"outputShape",type:"number[]"},{start:3,name:"fillValue",type:"number"}],attrs:[{tfName:"interpolation",name:"interpolation",type:"string"},{tfName:"fill_mode",name:"fillMode",type:"string"}]}];var ou={};Et(ou,{json:()=>P$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var P$=[{tfOpName:"Equal",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"NotEqual",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Greater",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"GreaterEqual",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Less",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"LessEqual",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"LogicalAnd",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"LogicalNot",category:"logical",inputs:[{start:0,name:"a",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"LogicalOr",category:"logical",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Select",category:"logical",inputs:[{start:0,name:"condition",type:"tensor"},{start:1,name:"a",type:"tensor"},{start:2,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"SelectV2",category:"logical",inputs:[{start:0,name:"condition",type:"tensor"},{start:1,name:"a",type:"tensor"},{start:2,name:"b",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"BitwiseAnd",category:"logical",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"y",type:"tensor"}]}];var nu={};Et(nu,{json:()=>B$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var B$=[{tfOpName:"_FusedMatMul",category:"matrices",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"},{start:2,end:0,name:"args",type:"tensors"}],attrs:[{tfName:"num_args",name:"numArgs",type:"number"},{tfName:"fused_ops",name:"fusedOps",type:"string[]",defaultValue:[]},{tfName:"epsilon",name:"epsilon",type:"number",defaultValue:1e-4},{tfName:"transpose_a",name:"transposeA",type:"bool",defaultValue:!1},{tfName:"transpose_b",name:"transposeB",type:"bool",defaultValue:!1},{tfName:"leakyrelu_alpha",name:"leakyreluAlpha",type:"number",defaultValue:.2},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"MatMul",category:"matrices",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"transpose_a",name:"transposeA",type:"bool",defaultValue:!1},{tfName:"transpose_b",name:"transposeB",type:"bool",defaultValue:!1},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"BatchMatMul",category:"matrices",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"adj_x",name:"transposeA",type:"bool",defaultValue:!1},{tfName:"adj_y",name:"transposeB",type:"bool",defaultValue:!1},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"BatchMatMulV2",category:"matrices",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"b",type:"tensor"}],attrs:[{tfName:"adj_x",name:"transposeA",type:"bool",defaultValue:!1},{tfName:"adj_y",name:"transposeB",type:"bool",defaultValue:!1},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Transpose",category:"matrices",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"perm",type:"number[]"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Einsum",category:"matrices",inputs:[{start:0,end:0,name:"tensors",type:"tensors"}],attrs:[{tfName:"equation",name:"equation",type:"string"},{tfName:"N",name:"n",type:"number",defaultValue:2},{tfName:"T",name:"dtype",type:"dtype"}]},{tfOpName:"MatrixBandPart",category:"matrices",inputs:[{start:0,name:"a",type:"tensor"},{start:1,name:"numLower",type:"tensor"},{start:1,name:"numUpper",type:"tensor"}]}];var su={};Et(su,{json:()=>V$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var V$=[{tfOpName:"EuclideanNorm",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool",defaultValue:!1}]},{tfOpName:"FusedBatchNorm",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"scale",type:"tensor"},{start:2,name:"offset",type:"tensor"},{start:3,name:"mean",type:"tensor"},{start:4,name:"variance",type:"tensor"}],attrs:[{tfName:"epsilon",name:"epsilon",type:"number",defaultValue:.001},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0}]},{tfOpName:"FusedBatchNormV2",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"scale",type:"tensor"},{start:2,name:"offset",type:"tensor"},{start:3,name:"mean",type:"tensor"},{start:4,name:"variance",type:"tensor"}],attrs:[{tfName:"epsilon",name:"epsilon",type:"number",defaultValue:.001},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0}]},{tfOpName:"FusedBatchNormV3",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"scale",type:"tensor"},{start:2,name:"offset",type:"tensor"},{start:3,name:"mean",type:"tensor"},{start:4,name:"variance",type:"tensor"}],attrs:[{tfName:"epsilon",name:"epsilon",type:"number",defaultValue:.001},{tfName:"data_format",name:"dataFormat",type:"string",notSupported:!0}]},{tfOpName:"LRN",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"depth_radius",name:"radius",type:"number",defaultValue:5},{tfName:"bias",name:"bias",type:"number",defaultValue:1},{tfName:"alpha",name:"alpha",type:"number",defaultValue:1},{tfName:"beta",name:"beta",type:"number",defaultValue:.5}]},{tfOpName:"Softmax",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"LogSoftmax",category:"normalization",inputs:[{start:0,name:"x",type:"tensor"}]}];var au={};Et(au,{json:()=>z$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var z$=[{tfOpName:"Bincount",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"size",type:"number"},{start:2,name:"weights",type:"tensor"}]},{tfOpName:"DenseBincount",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"size",type:"number"},{start:2,name:"weights",type:"tensor"}],attrs:[{tfName:"binary_output",name:"binaryOutput",type:"bool"}]},{tfOpName:"Max",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"Mean",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"Min",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"Sum",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"All",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"Any",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"}]},{tfOpName:"ArgMax",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}]},{tfOpName:"ArgMin",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}]},{tfOpName:"Prod",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}],attrs:[{tfName:"keep_dims",name:"keepDims",type:"bool"},{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"Cumprod",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}],attrs:[{tfName:"exclusive",name:"exclusive",type:"bool"},{tfName:"reverse",name:"reverse",type:"bool"}]},{tfOpName:"Cumsum",category:"reduction",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}],attrs:[{tfName:"exclusive",name:"exclusive",type:"bool"},{tfName:"reverse",name:"reverse",type:"bool"}]}];var iu={};Et(iu,{json:()=>L$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var L$=[{tfOpName:"ConcatV2",category:"slice_join",inputs:[{start:0,end:-1,name:"tensors",type:"tensors"},{start:-1,name:"axis",type:"number"}],attrs:[{tfName:"N",name:"n",type:"number",defaultValue:2}]},{tfOpName:"Concat",category:"slice_join",inputs:[{start:1,end:0,name:"tensors",type:"tensors"},{start:0,name:"axis",type:"number"}],attrs:[{tfName:"N",name:"n",type:"number",defaultValue:2}]},{tfOpName:"GatherV2",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"indices",type:"tensor"},{start:2,name:"axis",type:"number",defaultValue:0}],attrs:[{tfName:"batch_dims",name:"batchDims",type:"number",defaultValue:0}]},{tfOpName:"Gather",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"indices",type:"tensor"}],attrs:[{tfName:"validate_indices",name:"validateIndices",type:"bool",notSupported:!0}]},{tfOpName:"Reverse",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"dims",type:"bool[]"}]},{tfOpName:"ReverseV2",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number[]"}]},{tfOpName:"Slice",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"begin",type:"number[]"},{start:2,name:"size",type:"number[]"}]},{tfOpName:"StridedSlice",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"begin",type:"number[]"},{start:2,name:"end",type:"number[]"},{start:3,name:"strides",type:"number[]"}],attrs:[{tfName:"begin_mask",name:"beginMask",type:"number",defaultValue:0},{tfName:"end_mask",name:"endMask",type:"number",defaultValue:0},{tfName:"new_axis_mask",name:"newAxisMask",type:"number",defaultValue:0},{tfName:"ellipsis_mask",name:"ellipsisMask",type:"number",defaultValue:0},{tfName:"shrink_axis_mask",name:"shrinkAxisMask",type:"number",defaultValue:0}]},{tfOpName:"Pack",category:"slice_join",inputs:[{start:0,end:0,name:"tensors",type:"tensors"}],attrs:[{tfName:"axis",name:"axis",type:"number",defaultValue:0}]},{tfOpName:"Unpack",category:"slice_join",inputs:[{start:0,name:"tensor",type:"tensor"}],attrs:[{tfName:"axis",name:"axis",type:"number",defaultValue:0},{tfName:"num",name:"num",type:"number",defaultValue:0,notSupported:!0}]},{tfOpName:"Tile",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"reps",type:"number[]"}]},{tfOpName:"Split",category:"slice_join",inputs:[{start:0,name:"axis",type:"number",defaultValue:0},{start:1,name:"x",type:"tensor"}],attrs:[{tfName:"num_split",name:"numOrSizeSplits",type:"number",defaultValue:1}]},{tfOpName:"SplitV",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"numOrSizeSplits",type:"number[]"},{start:2,name:"axis",type:"number",defaultValue:0}]},{tfOpName:"ScatterNd",category:"slice_join",inputs:[{start:0,name:"indices",type:"tensor"},{start:1,name:"values",type:"tensor"},{start:2,name:"shape",type:"number[]"}]},{tfOpName:"GatherNd",category:"slice_join",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"indices",type:"tensor"}]},{tfOpName:"SparseToDense",category:"slice_join",inputs:[{start:0,name:"sparseIndices",type:"tensor"},{start:1,name:"outputShape",type:"number[]"},{start:2,name:"sparseValues",type:"tensor"},{start:3,name:"defaultValue",type:"tensor"}],attrs:[{tfName:"validate_indices",name:"validateIndices",type:"bool",defaultValue:!1,notSupported:!0}]},{tfOpName:"TensorScatterUpdate",category:"slice_join",inputs:[{start:0,name:"tensor",type:"tensor"},{start:1,name:"indices",type:"tensor"},{start:2,name:"values",type:"tensor"}]}];var pu={};Et(pu,{json:()=>G$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var G$=[{tfOpName:"SparseFillEmptyRows",category:"sparse",inputs:[{start:0,name:"indices",type:"tensor"},{start:1,name:"values",type:"tensor"},{start:2,name:"denseShape",type:"tensor"},{start:3,name:"defaultValue",type:"tensor"}]},{tfOpName:"SparseReshape",category:"sparse",inputs:[{start:0,name:"inputIndices",type:"tensor"},{start:1,name:"inputShape",type:"tensor"},{start:2,name:"newShape",type:"tensor"}],attrs:[{tfName:"T",name:"dtype",type:"dtype",notSupported:!0}]},{tfOpName:"SparseSegmentMean",category:"sparse",inputs:[{start:0,name:"data",type:"tensor"},{start:1,name:"indices",type:"tensor"},{start:2,name:"segmentIds",type:"tensor"}]},{tfOpName:"SparseSegmentSum",category:"sparse",inputs:[{start:0,name:"data",type:"tensor"},{start:1,name:"indices",type:"tensor"},{start:2,name:"segmentIds",type:"tensor"}]}];var cu={};Et(cu,{json:()=>W$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var W$=[{tfOpName:"FFT",category:"spectral",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"IFFT",category:"spectral",inputs:[{start:0,name:"x",type:"tensor"}]},{tfOpName:"RFFT",category:"spectral",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"fft_length",type:"number",notSupported:!0}]},{tfOpName:"IRFFT",category:"spectral",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"fft_length",type:"number",notSupported:!0}]}];var lu={};Et(lu,{json:()=>q$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var q$=[{tfOpName:"StaticRegexReplace",category:"string",inputs:[{start:0,name:"input",type:"tensor"}],attrs:[{tfName:"pattern",name:"pattern",type:"string"},{tfName:"rewrite",name:"rewrite",type:"string"},{tfName:"replace_global",name:"replaceGlobal",type:"bool"}]},{tfOpName:"StringNGrams",category:"string",inputs:[{start:0,name:"data",type:"tensor"},{start:1,name:"dataSplits",type:"tensor"}],attrs:[{tfName:"separator",name:"separator",type:"string"},{tfName:"ngram_widths",name:"nGramWidths",type:"number[]"},{tfName:"left_pad",name:"leftPad",type:"string"},{tfName:"right_pad",name:"rightPad",type:"string"},{tfName:"pad_width",name:"padWidth",type:"number"},{tfName:"preserve_short_sequences",name:"preserveShortSequences",type:"bool"}],outputs:["ngrams","ngrams_splits"]},{tfOpName:"StringSplit",category:"string",inputs:[{start:0,name:"input",type:"tensor"},{start:1,name:"delimiter",type:"tensor"}],attrs:[{tfName:"skip_empty",name:"skipEmpty",type:"bool"}],outputs:["indices","values","shape"]},{tfOpName:"StringToHashBucketFast",category:"string",inputs:[{start:0,name:"input",type:"tensor"}],attrs:[{tfName:"num_buckets",name:"numBuckets",type:"number"}]}];var uu={};Et(uu,{json:()=>H$});/**
 * @license
 * Copyright 2023 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var H$=[{tfOpName:"Cast",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"SrcT",name:"sdtype",type:"dtype",notSupported:!0},{tfName:"DstT",name:"dtype",type:"dtype"}]},{tfOpName:"ExpandDims",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"axis",type:"number"}]},{tfOpName:"MirrorPad",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"padding",type:"number[]"}],attrs:[{tfName:"mode",name:"mode",type:"string"}]},{tfOpName:"Pad",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"padding",type:"number[]"}],attrs:[{tfName:"constant_value",name:"constantValue",type:"number",defaultValue:0}]},{tfOpName:"PadV2",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"padding",type:"number[]"},{start:2,name:"constantValue",type:"number",defaultValue:0}]},{tfOpName:"Reshape",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"shape",type:"number[]"}]},{tfOpName:"EnsureShape",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"shape",type:"number[]"}]},{tfOpName:"Squeeze",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"axis",tfDeprecatedName:"squeeze_dims",name:"axis",type:"number[]"}]},{tfOpName:"SpaceToBatchND",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"blockShape",type:"number[]"},{start:2,name:"paddings",type:"number[]"}]},{tfOpName:"BatchToSpaceND",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"blockShape",type:"number[]"},{start:2,name:"crops",type:"number[]"}]},{tfOpName:"DepthToSpace",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"}],attrs:[{tfName:"block_size",name:"blockSize",type:"number"},{tfName:"data_format",name:"dataFormat",type:"string"}]},{tfOpName:"BroadcastTo",category:"transformation",inputs:[{start:0,name:"x",type:"tensor"},{start:1,name:"shape",type:"number[]"}],attrs:[]},{tfOpName:"BroadcastArgs",category:"transformation",inputs:[{start:0,name:"s0",type:"tensor"},{start:1,name:"s1",type:"tensor"}],attrs:[]}];/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Fs=class{static get Instance(){return this._instance||(this._instance=new this)}constructor(){let t=[Kl,jl,Xl,Yl,Zl,Jl,Ql,tu,eu,ru,ou,nu,su,au,iu,pu,cu,lu,uu],e=[].concat(...t.map(o=>o.json));this.opMappers=e.reduce((o,n)=>(o[n.tfOpName]=n,o),{})}transformGraph(t,e={}){let o=t.node,n=[],s=[],a=[],i=o.reduce((x,d)=>(x[d.name]=this.mapNode(d),d.op.startsWith("Placeholder")?n.push(x[d.name]):d.op==="Const"?s.push(x[d.name]):(d.input==null||d.input.length===0)&&a.push(x[d.name]),x),{}),p=[],c=[],l={},u={};e!=null&&(l=this.mapSignatureEntries(e.inputs),u=this.mapSignatureEntries(e.outputs));let m=Object.keys(i);m.forEach(x=>{let d=i[x];d.inputNames.forEach((b,k)=>{let[I,,v]=je(b),E=i[I];if(E.outputs!=null){let A=E.outputs.indexOf(v);if(A!==-1){let $="".concat(I,":").concat(A);d.inputNames[k]=$}}d.inputs.push(E),E.children.push(d)})}),Object.keys(u).length===0?m.forEach(x=>{let d=i[x];d.children.length===0&&c.push(d)}):Object.keys(u).forEach(x=>{let[d]=je(x),b=i[d];b!=null&&(b.signatureKey=u[x],c.push(b))}),Object.keys(l).length>0?Object.keys(l).forEach(x=>{let[d]=je(x),b=i[d];b&&(b.signatureKey=l[x],p.push(b))}):p=n;let f={};t.library!=null&&t.library.function!=null&&(f=t.library.function.reduce((x,d)=>(x[d.signature.name]=this.mapFunction(d),x),{}));let h={nodes:i,inputs:p,outputs:c,weights:s,placeholders:n,signature:e,functions:f};return a.length>0&&(h.initNodes=a),h}mapSignatureEntries(t){return Object.keys(t||{}).reduce((e,o)=>(e[t[o].name]=o,e),{})}mapNode(t){let e=zp(t.op)||this.opMappers[t.op]||{};t.attr==null&&(t.attr={});let o={name:t.name,op:t.op,category:e.category,inputNames:(t.input||[]).map(n=>n.startsWith("^")?n.slice(1):n),inputs:[],children:[],inputParams:{},attrParams:{},rawAttrs:t.attr,outputs:e.outputs};return e.inputs!=null&&(o.inputParams=e.inputs.reduce((n,s)=>(n[s.name]={type:s.type,inputIndexStart:s.start,inputIndexEnd:s.end},n),{})),e.attrs!=null&&(o.attrParams=e.attrs.reduce((n,s)=>{let a=s.type,i;switch(s.type){case"string":i=Gp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Gp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"string[]":i=Xp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Xp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"number":i=qp(t.attr,s.tfName,s.defaultValue||0),i===void 0&&s.tfDeprecatedName&&(i=qp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"number[]":i=jp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=jp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"bool":i=Wp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Wp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"bool[]":i=Zp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Zp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"shape":i=Kp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Kp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"shape[]":i=Yp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Yp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"dtype":i=Hp(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Hp(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"dtype[]":i=Up(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=Up(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"func":i=y0(t.attr,s.tfName,s.defaultValue),i===void 0&&s.tfDeprecatedName&&(i=y0(t.attr,s.tfDeprecatedName,s.defaultValue));break;case"tensor":case"tensors":break;default:throw new Error("Unsupported param type: ".concat(s.type," for op: ").concat(t.op))}return n[s.name]={value:i,type:a},n},{})),o}mapFunction(t){let e=t.nodeDef,o=[],n=[],s={};e!=null&&(s=e.reduce((u,m)=>(u[m.name]=this.mapNode(m),m.op==="Const"&&n.push(u[m.name]),u),{}));let a=[],i=[];t.signature.inputArg.forEach(u=>{let[m]=je(u.name),f={name:m,op:"Placeholder",inputs:[],inputNames:[],category:"graph",inputParams:{},attrParams:{dtype:{value:mu(u.type),type:"dtype"}},children:[]};f.signatureKey=u.name,a.push(f),s[m]=f}),Object.keys(s).forEach(u=>{let m=s[u];m.inputNames.forEach((f,h)=>{let[x,,d]=je(f),b=s[x];if(b.outputs!=null){let k=b.outputs.indexOf(d);if(k!==-1){let I="".concat(x,":").concat(k);m.inputNames[h]=I}}m.inputs.push(b),b.children.push(m)})});let c=t.ret;t.signature.outputArg.forEach(u=>{let[m,f]=je(c[u.name]),h=s[m];h!=null&&(h.defaultOutput=f,i.push(h))});let l=this.mapArgsToSignature(t);return{nodes:s,inputs:a,outputs:i,weights:n,placeholders:o,signature:l}}mapArgsToSignature(t){return{methodName:t.signature.name,inputs:t.signature.inputArg.reduce((e,o)=>(e[o.name]=this.mapArgToTensorInfo(o),e),{}),outputs:t.signature.outputArg.reduce((e,o)=>(e[o.name]=this.mapArgToTensorInfo(o,t.ret),e),{})}}mapArgToTensorInfo(t,e){let o=t.name;return e!=null&&(o=e[o]),{name:o,dtype:t.type}}};function U$(r){let t=rt().global;if(typeof t.atob<"u")return t.atob(r);if(typeof Buffer<"u")return new Buffer(r,"base64").toString();throw new Error("Unable to decode base64 in this environment. Missing built-in atob() or Buffer()")}function x0(r,t){let e=Array.isArray(r)?String.fromCharCode.apply(null,r):U$(r);return t?e:e.toLowerCase()}function Gp(r,t,e,o=!1){let n=r[t];return n!=null?x0(n.s,o):e}function Wp(r,t,e){let o=r[t];return o?o.b:e}function qp(r,t,e){let o=r[t]||{},n=o.i!=null?o.i:o.f!=null?o.f:e;return typeof n=="number"?n:parseInt(n,10)}function mu(r){switch(typeof r=="string"&&(r=be[r]),r){case be.DT_FLOAT:case be.DT_HALF:return"float32";case be.DT_INT32:case be.DT_INT64:case be.DT_INT8:case be.DT_UINT8:return"int32";case be.DT_BOOL:return"bool";case be.DT_DOUBLE:return"float32";case be.DT_STRING:return"string";case be.DT_COMPLEX64:case be.DT_COMPLEX128:return"complex64";default:return null}}function y0(r,t,e){let o=r[t];return o&&o.func?o.func.name:e}function Hp(r,t,e){let o=r[t];return o&&o.type?mu(o.type):e}function Up(r,t,e){let o=r[t];return o&&o.list&&o.list.type?o.list.type.map(n=>mu(n)):e}function b0(r){if(!r.unknownRank)return r.dim!=null?r.dim.map(t=>typeof t.size=="number"?t.size:parseInt(t.size,10)):[]}function Kp(r,t,e){let o=r[t];return o&&o.shape?b0(o.shape):e}function jp(r,t,e){let o=r[t];return o?((o.list.f&&o.list.f.length?o.list.f:o.list.i)||[]).map(n=>typeof n=="number"?n:parseInt(n,10)):e}function Xp(r,t,e,o=!1){let n=r[t];return n&&n.list&&n.list.s?n.list.s.map(s=>x0(s,o)):e}function Yp(r,t,e){let o=r[t];return o&&o.list&&o.list.shape?o.list.shape.map(n=>b0(n)):e}function Zp(r,t,e){let o=r[t];return o&&o.list&&o.list.b?o.list.b:e}/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Jp=class{constructor(t,e,o){this.node=t,this.tensorMap=e,this.context=o,this.inputs=[],this.attrs={},this.inputs=t.inputNames.map(n=>this.getInput(n)),t.rawAttrs!=null&&(this.attrs=Object.keys(t.rawAttrs).reduce((n,s)=>(n[s]=this.getAttr(s),n),{}))}getInput(t){return qt(t,this.tensorMap,this.context)}getAttr(t,e){let o=this.node.rawAttrs[t];if(o.tensor!=null)return qt(t,this.tensorMap,this.context);if(o.i!=null||o.f!=null)return qp(this.node.rawAttrs,t,e);if(o.s!=null)return Gp(this.node.rawAttrs,t,e);if(o.b!=null)return Wp(this.node.rawAttrs,t,e);if(o.shape!=null)return Kp(this.node.rawAttrs,t,e);if(o.type!=null)return Hp(this.node.rawAttrs,t,e);if(o.list!=null){if(o.list.i!=null||o.list.f!=null)return jp(this.node.rawAttrs,t,e);if(o.list.s!=null)return Xp(this.node.rawAttrs,t,e);if(o.list.shape!=null)return Yp(this.node.rawAttrs,t,e);if(o.list.b!=null)return Zp(this.node.rawAttrs,t,e);if(o.list.type!=null)return Up(this.node.rawAttrs,t,e)}return e}};var bt={};Et(bt,{OP_SCOPE_SUFFIX:()=>Mc,abs:()=>Yt,acos:()=>Bm,acosh:()=>Vm,add:()=>Q,addN:()=>zm,all:()=>Gm,any:()=>qm,argMax:()=>Hm,argMin:()=>Um,asin:()=>Km,asinh:()=>jm,atan:()=>Xm,atan2:()=>Ym,atanh:()=>Zm,avgPool:()=>Oi,avgPool3d:()=>tf,basicLSTMCell:()=>ef,batchNorm:()=>Mr,batchNorm2d:()=>of,batchNorm3d:()=>nf,batchNorm4d:()=>sf,batchToSpaceND:()=>Ri,bincount:()=>Mi,bitwiseAnd:()=>af,booleanMaskAsync:()=>XI,broadcastArgs:()=>pf,broadcastTo:()=>Pr,buffer:()=>et,cast:()=>Tt,ceil:()=>cf,clipByValue:()=>lf,clone:()=>Ie,complex:()=>fe,concat:()=>At,concat1d:()=>uf,concat2d:()=>mf,concat3d:()=>ff,concat4d:()=>df,conv1d:()=>hf,conv2d:()=>Br,conv2dTranspose:()=>gf,conv3d:()=>yf,conv3dTranspose:()=>bf,cos:()=>Nf,cosh:()=>wf,cosineWindow:()=>bs,cumprod:()=>Tf,cumsum:()=>Sf,denseBincount:()=>If,depthToSpace:()=>kf,depthwiseConv2d:()=>Wo,diag:()=>vf,dilation2d:()=>Ef,div:()=>gt,divNoNan:()=>$f,dot:()=>Cf,dropout:()=>i1,einsum:()=>zr,elu:()=>zi,enclosingPowerOfTwo:()=>hl,ensureShape:()=>Df,equal:()=>Vi,erf:()=>Ff,euclideanNorm:()=>Bf,exp:()=>Me,expandDims:()=>Ke,expm1:()=>Vf,eye:()=>Li,fft:()=>Uo,fill:()=>or,floor:()=>Gi,floorDiv:()=>_i,fused:()=>gl,gather:()=>Wi,gatherND:()=>s1,greater:()=>co,greaterEqual:()=>qi,ifft:()=>go,imag:()=>Gr,image:()=>uk,inTopKAsync:()=>c1,irfft:()=>lp,isFinite:()=>zf,isInf:()=>Lf,isNaN:()=>Gf,leakyRelu:()=>Hi,less:()=>gs,lessEqual:()=>qo,linalg:()=>mk,linspace:()=>Wf,localResponseNormalization:()=>Hf,log:()=>wr,log1p:()=>Ui,logSigmoid:()=>jf,logSoftmax:()=>Xf,logSumExp:()=>ji,logicalAnd:()=>lo,logicalNot:()=>Xi,logicalOr:()=>Yi,logicalXor:()=>Yf,losses:()=>fk,lowerBound:()=>Zf,matMul:()=>St,max:()=>nr,maxPool:()=>Ji,maxPool3d:()=>Jf,maxPoolWithArgmax:()=>Qf,maximum:()=>Qi,mean:()=>uo,meshgrid:()=>td,min:()=>hs,minimum:()=>mo,mirrorPad:()=>ed,mod:()=>rd,moments:()=>od,movingAverage:()=>JI,mul:()=>H,multiRNNCell:()=>nd,multinomial:()=>sd,neg:()=>ee,norm:()=>po,notEqual:()=>tp,oneHot:()=>ad,ones:()=>ar,onesLike:()=>id,op:()=>N,outerProduct:()=>pd,pad:()=>ir,pad1d:()=>cd,pad2d:()=>ld,pad3d:()=>ud,pad4d:()=>md,pool:()=>fd,pow:()=>Nr,prelu:()=>rp,print:()=>Fi,prod:()=>dd,raggedGather:()=>hd,raggedRange:()=>gd,raggedTensorToTensor:()=>yd,rand:()=>xd,randomGamma:()=>Rd,randomNormal:()=>ip,randomStandardNormal:()=>Md,randomUniform:()=>Ho,randomUniformInt:()=>Pd,range:()=>Wr,real:()=>Tr,reciprocal:()=>Bd,relu:()=>qr,relu6:()=>pp,reshape:()=>F,reverse:()=>Ce,reverse1d:()=>Vd,reverse2d:()=>zd,reverse3d:()=>Ld,reverse4d:()=>Gd,rfft:()=>Ko,round:()=>cp,rsqrt:()=>Wd,scalar:()=>at,scatterND:()=>t1,searchSorted:()=>ys,selu:()=>qd,separableConv2d:()=>Hd,setdiff1dAsync:()=>Ud,sigmoid:()=>rr,sign:()=>Kd,signal:()=>lk,sin:()=>jd,sinh:()=>Xd,slice:()=>yt,slice1d:()=>Yd,slice2d:()=>Zd,slice3d:()=>Jd,slice4d:()=>Qd,softmax:()=>th,softplus:()=>Ki,spaceToBatchND:()=>ep,sparse:()=>dk,sparseToDense:()=>o1,spectral:()=>ck,split:()=>Sr,sqrt:()=>he,square:()=>Zt,squaredDifference:()=>up,squeeze:()=>jo,stack:()=>ce,step:()=>mp,stridedSlice:()=>rh,string:()=>hk,sub:()=>st,sum:()=>It,tan:()=>oh,tanh:()=>ds,tensor:()=>pe,tensor1d:()=>Jt,tensor2d:()=>Hr,tensor3d:()=>nh,tensor4d:()=>fp,tensor5d:()=>sh,tensor6d:()=>ah,tensorScatterUpdate:()=>ch,tile:()=>Lr,topk:()=>lh,transpose:()=>gp,truncatedNormal:()=>uh,unique:()=>mh,unsortedSegmentSum:()=>fh,unstack:()=>De,upperBound:()=>dh,variable:()=>hh,where:()=>$e,whereAsync:()=>hp,zeros:()=>sr,zerosLike:()=>Ht});/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 *//**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var N0=(r,t,e,o=bt)=>{switch(r.op){case"BiasAdd":case"AddV2":case"Add":return[o.add(g("a",r,t,e),g("b",r,t,e))];case"AddN":return[o.addN(g("tensors",r,t,e))];case"FloorMod":case"Mod":return[o.mod(g("a",r,t,e),g("b",r,t,e))];case"Mul":return[o.mul(g("a",r,t,e),g("b",r,t,e))];case"RealDiv":case"Div":return[o.div(g("a",r,t,e),g("b",r,t,e))];case"DivNoNan":return[o.divNoNan(g("a",r,t,e),g("b",r,t,e))];case"FloorDiv":return[o.floorDiv(g("a",r,t,e),g("b",r,t,e))];case"Sub":return[o.sub(g("a",r,t,e),g("b",r,t,e))];case"Minimum":return[o.minimum(g("a",r,t,e),g("b",r,t,e))];case"Maximum":return[o.maximum(g("a",r,t,e),g("b",r,t,e))];case"Pow":return[o.pow(g("a",r,t,e),g("b",r,t,e))];case"SquaredDifference":return[o.squaredDifference(g("a",r,t,e),g("b",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var w0=(r,t,e,o=bt)=>{switch(r.op){case"Abs":case"ComplexAbs":return[o.abs(g("x",r,t,e))];case"Acos":return[o.acos(g("x",r,t,e))];case"Acosh":return[o.acosh(g("x",r,t,e))];case"Asin":return[o.asin(g("x",r,t,e))];case"Asinh":return[o.asinh(g("x",r,t,e))];case"Atan":return[o.atan(g("x",r,t,e))];case"Atan2":return[o.atan2(g("x",r,t,e),g("y",r,t,e))];case"Atanh":return[o.atanh(g("x",r,t,e))];case"Ceil":return[o.ceil(g("x",r,t,e))];case"Complex":return[o.complex(g("real",r,t,e),g("imag",r,t,e))];case"Cos":return[o.cos(g("x",r,t,e))];case"Cosh":return[o.cosh(g("x",r,t,e))];case"Elu":return[o.elu(g("x",r,t,e))];case"Erf":return[o.erf(g("x",r,t,e))];case"Exp":return[o.exp(g("x",r,t,e))];case"Expm1":return[o.expm1(g("x",r,t,e))];case"Floor":return[o.floor(g("x",r,t,e))];case"Log":return[o.log(g("x",r,t,e))];case"Log1p":return[o.log1p(g("x",r,t,e))];case"Imag":return[o.imag(g("x",r,t,e))];case"Neg":return[o.neg(g("x",r,t,e))];case"Reciprocal":return[o.reciprocal(g("x",r,t,e))];case"Real":return[o.real(g("x",r,t,e))];case"Relu":return[o.relu(g("x",r,t,e))];case"Round":return[o.round(g("x",r,t,e))];case"Selu":return[o.selu(g("x",r,t,e))];case"Sigmoid":return[o.sigmoid(g("x",r,t,e))];case"Sin":return[o.sin(g("x",r,t,e))];case"Sign":return[o.sign(g("x",r,t,e))];case"Sinh":return[o.sinh(g("x",r,t,e))];case"Softplus":return[o.softplus(g("x",r,t,e))];case"Sqrt":return[o.sqrt(g("x",r,t,e))];case"Square":return[o.square(g("x",r,t,e))];case"Tanh":return[o.tanh(g("x",r,t,e))];case"Tan":return[o.tan(g("x",r,t,e))];case"ClipByValue":return[o.clipByValue(g("x",r,t,e),g("clipValueMin",r,t,e),g("clipValueMax",r,t,e))];case"Relu6":return[o.relu6(g("x",r,t,e))];case"Rsqrt":return[o.rsqrt(qt(r.inputNames[0],t,e))];case"LeakyRelu":return[o.leakyRelu(g("x",r,t,e),g("alpha",r,t,e))];case"Prelu":return[o.prelu(g("x",r,t,e),g("alpha",r,t,e))];case"IsNan":return[o.isNaN(qt(r.inputNames[0],t,e))];case"IsInf":return[o.isInf(qt(r.inputNames[0],t,e))];case"IsFinite":return[o.isFinite(qt(r.inputNames[0],t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function ke(r,t,e=""){if(!(typeof r=="number"||typeof t=="number")){w.assert(r.length===t.length,()=>e+" Shapes ".concat(r," and ").concat(t," must match"));for(let o=0;o<r.length;o++){let n=r[o],s=t[o];w.assert(n<0||s<0||n===s,()=>e+" Shapes ".concat(r," and ").concat(t," must match"))}}}function T0(r){return!(typeof r=="number"||r.some(t=>t<0))}function en(r,t,e){let o=Qp(r,e),n=!T0(o);if(n&&t.length===0)throw new Error("Tried to calculate elements of an empty list"+" with non-fully-defined elementShape: ".concat(o));if(n&&t.forEach(s=>{o=Qp(s.shape,o)}),!T0(o))throw new Error("Non-fully-defined elementShape: ".concat(o));return o}function Qp(r,t){if(typeof r=="number")return t;if(typeof t=="number")return r;if(r.length!==t.length)throw new Error("Incompatible ranks during merge: ".concat(r," vs. ").concat(t));let e=[];for(let o=0;o<r.length;++o){let n=r[o],s=t[o];if(n>=0&&s>=0&&n!==s)throw new Error("Incompatible shape during merge: ".concat(r," vs. ").concat(t));e[o]=n>=0?n:s}return e}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var tc=class{constructor(t,e,o,n,s,a,i){this.name=t,this.dtype=e,this.maxSize=o,this.elementShape=n,this.identicalElementShapes=s,this.dynamicSize=a,this.clearAfterRead=i,this.tensors=[],this.closed_=!1,this.idTensor=at(0),de(this.idTensor)}get id(){return this.idTensor.id}get closed(){return this.closed_}clearAndClose(t){this.tensors.forEach(e=>{(t==null||!t.has(e.tensor.id))&&e.tensor.dispose()}),this.tensors=[],this.closed_=!0,this.idTensor.dispose()}size(){return this.tensors.length}read(t){if(this.closed_)throw new Error("TensorArray ".concat(this.name," has already been closed."));if(t<0||t>=this.size())throw new Error("Tried to read from index ".concat(t,", but array size is: ").concat(this.size()));let e=this.tensors[t];if(e.cleared)throw new Error("TensorArray ".concat(this.name,": Could not read index ").concat(t," twice because it was cleared after a previous read ")+"(perhaps try setting clear_after_read = false?).");return this.clearAfterRead&&(e.cleared=!0),e.read=!0,e.tensor}readMany(t){return t.map(e=>this.read(e))}write(t,e){if(this.closed_)throw new Error("TensorArray ".concat(this.name," has already been closed."));if(t<0||!this.dynamicSize&&t>=this.maxSize)throw new Error("Tried to write to index ".concat(t,", but array is not resizeable and size is: ").concat(this.maxSize));let o=this.tensors[t]||{};if(e.dtype!==this.dtype)throw new Error("TensorArray ".concat(this.name,": Could not write to TensorArray index ").concat(t,",\n          because the value dtype is ").concat(e.dtype,", but TensorArray dtype is ").concat(this.dtype,"."));if(this.size()===0&&(this.elementShape==null||this.elementShape.length===0)&&(this.elementShape=e.shape),ke(this.elementShape,e.shape,"TensorArray ".concat(this.name,": Could not write to TensorArray index ").concat(t,".")),o.read)throw new Error("TensorArray ".concat(this.name,": Could not write to TensorArray index ").concat(t,", because it has already been read."));if(o.written)throw new Error("TensorArray ".concat(this.name,": Could not write to TensorArray index ").concat(t,", because it has already been written."));o.tensor=e,de(e),o.written=!0,this.tensors[t]=o}writeMany(t,e){if(t.length!==e.length)throw new Error("TensorArray ".concat(this.name,": could not write multiple tensors,")+"because the index size: ".concat(t.length," is not the same as tensors size: ").concat(e.length,"."));t.forEach((o,n)=>this.write(o,e[n]))}gather(t,e){if(e&&e!==this.dtype)throw new Error("TensorArray dtype is ".concat(this.dtype," but gather requested dtype ").concat(e));if(t)t=t.slice(0,this.size());else{t=[];for(let n=0;n<this.size();n++)t.push(n)}if(t.length===0)return pe([],[0].concat(this.elementShape));let o=this.readMany(t);return ke(this.elementShape,o[0].shape,"TensorArray shape mismatch: "),ce(o,0)}concat(t){if(t&&t!==this.dtype)throw new Error("TensorArray dtype is ".concat(this.dtype," but concat requested dtype ").concat(t));if(this.size()===0)return pe([],[0].concat(this.elementShape));let e=[];for(let n=0;n<this.size();n++)e.push(n);let o=this.readMany(e);return ke(this.elementShape,o[0].shape,"TensorArray shape mismatch: tensor array shape (".concat(this.elementShape,") vs first tensor shape (").concat(o[0].shape,")")),At(o,0)}scatter(t,e){if(e.dtype!==this.dtype)throw new Error("TensorArray dtype is ".concat(this.dtype," but tensor has dtype ").concat(e.dtype));if(t.length!==e.shape[0])throw new Error("Expected len(indices) == tensor.shape[0], but saw: ".concat(t.length," vs. ").concat(e.shape[0]));let o=Math.max(...t);if(!this.dynamicSize&&o>=this.maxSize)throw new Error("Max index must be < array size (".concat(o,"  vs. ").concat(this.maxSize,")"));this.writeMany(t,De(e,0))}split(t,e){if(e.dtype!==this.dtype)throw new Error("TensorArray dtype is ".concat(this.dtype," but tensor has dtype ").concat(e.dtype));let o=0,n=t.map(p=>(o+=p,o));if(o!==e.shape[0])throw new Error("Expected sum of lengths to be equal to\n          tensor.shape[0], but sum of lengths is\n        ".concat(o,", and tensor's shape is: ").concat(e.shape));if(!this.dynamicSize&&t.length!==this.maxSize)throw new Error("TensorArray's size is not equal to the size of lengths (".concat(this.maxSize," vs. ").concat(t.length,"), ")+"and the TensorArray is not marked as dynamically resizeable");let s=o===0?0:e.size/o,a=[];ct(()=>{e=F(e,[1,o,s]);for(let p=0;p<t.length;++p){let l=[0,p===0?0:n[p-1],0],u=[1,t[p],s];a[p]=F(yt(e,l,u),this.elementShape)}return a});let i=[];for(let p=0;p<t.length;p++)i[p]=p;this.writeMany(i,a)}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var rn=class r{get id(){return this.idTensor.id}constructor(t,e,o,n=-1){this.tensors=t,this.elementShape=e,this.elementDtype=o,t?.forEach(s=>{if(o!==s.dtype)throw new Error("Invalid data types; op elements ".concat(o,", but list elements ").concat(s.dtype));ke(e,s.shape,"TensorList shape mismatch: "),de(s)}),this.idTensor=at(0),this.maxNumElements=n,de(this.idTensor)}copy(){return new r([...this.tensors],this.elementShape,this.elementDtype)}clearAndClose(t){this.tensors.forEach(e=>{(t==null||!t.has(e.id))&&e.dispose()}),this.tensors.length=0,this.idTensor.dispose()}size(){return this.tensors.length}stack(t,e,o=-1){if(e!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(e,", but list elements ").concat(this.elementDtype));if(o!==-1&&this.tensors.length!==o)throw new Error("Operation expected a list with ".concat(o," elements but got a list with ").concat(this.tensors.length," elements."));ke(t,this.elementShape,"TensorList shape mismatch: ");let n=en(this.elementShape,this.tensors,t);return ct(()=>{let s=this.tensors.map(a=>F(a,n));return ce(s,0)})}popBack(t,e){if(e!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(e,", but list elements ").concat(this.elementDtype));if(this.size()===0)throw new Error("Trying to pop from an empty list.");let o=en(this.elementShape,this.tensors,t),n=this.tensors.pop();return n.kept=!1,ke(n.shape,t,"TensorList shape mismatch: "),F(n,o)}pushBack(t){if(t.dtype!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(t.dtype,", but list elements ").concat(this.elementDtype));if(ke(t.shape,this.elementShape,"TensorList shape mismatch: "),this.maxNumElements===this.size())throw new Error("Trying to push element into a full list.");de(t),this.tensors.push(t)}resize(t){if(t<0)throw new Error("TensorListResize expects size to be non-negative. Got: ".concat(t));if(this.maxNumElements!==-1&&t>this.maxNumElements)throw new Error("TensorListResize input size ".concat(t," is greater maxNumElement ").concat(this.maxNumElements,"."));let e=new r([],this.elementShape,this.elementDtype,this.maxNumElements);e.tensors.length=t;for(let o=0;o<Math.min(this.tensors.length,t);++o)e.tensors[o]=this.tensors[o];return e}getItem(t,e,o){if(o!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(o,", but list elements ").concat(this.elementDtype));if(t<0||t>this.tensors.length)throw new Error("Trying to access element ".concat(t," in a list with ").concat(this.tensors.length," elements."));if(this.tensors[t]==null)throw new Error("element at index ".concat(t," is null."));ke(this.tensors[t].shape,e,"TensorList shape mismatch: ");let n=en(this.elementShape,this.tensors,e);return F(this.tensors[t],n)}setItem(t,e){if(e.dtype!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(e.dtype,", but list elements ").concat(this.elementDtype));if(t<0||this.maxNumElements!==-1&&t>=this.maxNumElements)throw new Error("Trying to set element ".concat(t," in a list with max ").concat(this.maxNumElements," elements."));ke(this.elementShape,e.shape,"TensorList shape mismatch: "),de(e),this.tensors[t]!=null&&(this.tensors[t].kept=!1),this.tensors[t]=e}gather(t,e,o){if(e!==this.elementDtype)throw new Error("Invalid data types; op elements ".concat(e,", but list elements ").concat(this.elementDtype));ke(this.elementShape,o,"TensorList shape mismatch: "),t=t.slice(0,this.size());let n=en(this.elementShape,this.tensors,o);return t.length===0?pe([],[0].concat(n)):ct(()=>{let s=t.map(a=>F(this.tensors[a],n));return ce(s,0)})}concat(t,e){if(t&&t!==this.elementDtype)throw new Error("TensorList dtype is ".concat(this.elementDtype," but concat requested dtype ").concat(t));ke(this.elementShape,e,"TensorList shape mismatch: ");let o=en(this.elementShape,this.tensors,e);return this.size()===0?pe([],[0].concat(o)):ct(()=>{let n=this.tensors.map(s=>F(s,o));return At(n,0)})}};function S0(r,t,e){let o=r.dtype;if(r.shape.length<1)throw new Error("Tensor must be at least a vector, but saw shape: ".concat(r.shape));if(r.dtype!==e)throw new Error("Invalid data types; op elements ".concat(r.dtype,", but list elements ").concat(e));let n=r.shape.slice(1);ke(n,t,"TensorList shape mismatch: ");let s=De(r);return new rn(s,t,o)}function I0(r,t,e,o){return new rn([],r,t,o)}function k0(r,t,e,o){if(t.length!==r.shape[0])throw new Error("Expected len(indices) == tensor.shape[0], but saw: ".concat(t.length," vs. ").concat(r.shape[0]));let n=Math.max(...t);if(o!=null&&o!==-1&&n>=o)throw new Error("Max index must be < array size (".concat(n,"  vs. ").concat(o,")"));let s=new rn([],e,r.dtype,o),a=De(r,0);return t.forEach((i,p)=>{s.setItem(i,a[p])}),s}function v0(r,t,e){let o=0,n=t.map(l=>(o+=l,o));if(o!==r.shape[0])throw new Error("Expected sum of lengths to be equal to\n          tensor.shape[0], but sum of lengths is\n        ".concat(o,", and tensor's shape is: ").concat(r.shape));let s=r.shape.slice(1),a=Qp(s,e),i=o===0?0:r.size/o,p=ct(()=>{let l=[];r=F(r,[1,o,i]);for(let u=0;u<t.length;++u){let f=[0,u===0?0:n[u-1],0],h=[1,t[u],i];l[u]=F(yt(r,f,h),a)}return r.dispose(),l}),c=new rn([],e,r.dtype,t.length);for(let l=0;l<p.length;l++)c.setItem(l,p[l]);return c}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var E0=async(r,t,e)=>{switch(r.op){case"If":case"StatelessIf":{let o=g("thenBranch",r,t,e),n=g("elseBranch",r,t,e),s=g("cond",r,t,e),a=g("args",r,t,e);return(await s.data())[0]?e.functionMap[o].executeFunctionAsync(a,e.tensorArrayMap,e.tensorListMap):e.functionMap[n].executeFunctionAsync(a,e.tensorArrayMap,e.tensorListMap)}case"While":case"StatelessWhile":{let o=g("body",r,t,e),n=g("cond",r,t,e),s=g("args",r,t,e),a=await e.functionMap[n].executeFunctionAsync(s,e.tensorArrayMap,e.tensorListMap),i=s.map(l=>l.id),p=await a[0].data();a.forEach(l=>{!l.kept&&i.indexOf(l.id)===-1&&l.dispose()});let c=s;for(;p[0];){let l=c;c=await e.functionMap[o].executeFunctionAsync(c,e.tensorArrayMap,e.tensorListMap);let u=c.map(f=>f.id);l.forEach(f=>{!f.kept&&i.indexOf(f.id)===-1&&u.indexOf(f.id)===-1&&f.dispose()});let m=await e.functionMap[n].executeFunctionAsync(c,e.tensorArrayMap,e.tensorListMap);p=await m[0].data(),m.forEach(f=>{!f.kept&&i.indexOf(f.id)===-1&&u.indexOf(f.id)===-1&&f.dispose()})}return c}case"LoopCond":{let o=g("pred",r,t,e);return[Xe(o)]}case"Switch":{let o=g("pred",r,t,e),n=g("data",r,t,e);return n.kept||(n=Xe(n)),(await o.data())[0]?[void 0,n]:[n,void 0]}case"Merge":{let o=r.inputNames.find(n=>qt(n,t,e)!==void 0);if(o){let n=qt(o,t,e);return[Xe(n)]}return}case"Enter":{let o=g("frameName",r,t,e),n=g("tensor",r,t,e);return e.enterFrame(o),[Xe(n)]}case"Exit":{let o=g("tensor",r,t,e);return e.exitFrame(),[Xe(o)]}case"NextIteration":{let o=g("tensor",r,t,e);return e.nextIteration(),[Xe(o)]}case"TensorArrayV3":{let o=g("size",r,t,e),n=g("dtype",r,t,e),s=g("elementShape",r,t,e),a=g("dynamicSize",r,t,e),i=g("clearAfterRead",r,t,e),p=g("identicalElementShapes",r,t,e),c=g("name",r,t,e),l=new tc(c,n,o,s,p,a,i);return e.addTensorArray(l),[l.idTensor,at(1)]}case"TensorArrayWriteV3":{let o=g("tensorArrayId",r,t,e),n=g("index",r,t,e),s=g("tensor",r,t,e),a=e.getTensorArray(o.id);return a.write(n,s),[a.idTensor]}case"TensorArrayReadV3":{let o=g("tensorArrayId",r,t,e),n=g("index",r,t,e);return[e.getTensorArray(o.id).read(n)]}case"TensorArrayGatherV3":{let o=g("tensorArrayId",r,t,e),n=g("indices",r,t,e),s=g("dtype",r,t,e);return[e.getTensorArray(o.id).gather(n,s)]}case"TensorArrayScatterV3":{let o=g("tensorArrayId",r,t,e),n=g("indices",r,t,e),s=g("tensor",r,t,e),a=e.getTensorArray(o.id);return a.scatter(n,s),[a.idTensor]}case"TensorArrayConcatV3":{let o=g("tensorArrayId",r,t,e),n=e.getTensorArray(o.id),s=g("dtype",r,t,e);return[n.concat(s)]}case"TensorArraySplitV3":{let o=g("tensorArrayId",r,t,e),n=g("tensor",r,t,e),s=g("lengths",r,t,e),a=e.getTensorArray(o.id);return a.split(s,n),[a.idTensor]}case"TensorArraySizeV3":{let o=g("tensorArrayId",r,t,e),n=e.getTensorArray(o.id);return[at(n.size(),"int32")]}case"TensorArrayCloseV3":{let o=g("tensorArrayId",r,t,e),n=e.getTensorArray(o.id);return n.clearAndClose(),[n.idTensor]}case"TensorListSetItem":{let o=g("tensorListId",r,t,e),n=g("index",r,t,e),s=g("tensor",r,t,e),a=e.getTensorList(o.id);return a.setItem(n,s),[a.idTensor]}case"TensorListGetItem":{let o=g("tensorListId",r,t,e),n=g("index",r,t,e),s=g("elementShape",r,t,e),a=g("elementDType",r,t,e);return[e.getTensorList(o.id).getItem(n,s,a)]}case"TensorListScatterV2":case"TensorListScatter":{let o=g("indices",r,t,e),n=g("tensor",r,t,e),s=g("elementShape",r,t,e),a=g("numElements",r,t,e),i=k0(n,o,s,a);return e.addTensorList(i),[i.idTensor]}case"TensorListReserve":case"EmptyTensorList":{let o=g("elementShape",r,t,e),n=g("elementDType",r,t,e),s;r.op==="TensorListReserve"?s="numElements":s="maxNumElements";let a=g(s,r,t,e),i=r.op==="TensorListReserve"?-1:a,p=I0(o,n,a,i);return e.addTensorList(p),[p.idTensor]}case"TensorListGather":{let o=g("tensorListId",r,t,e),n=g("indices",r,t,e),s=g("elementShape",r,t,e),a=g("elementDType",r,t,e);return[e.getTensorList(o.id).gather(n,a,s)]}case"TensorListStack":{let o=g("tensorListId",r,t,e),n=g("elementShape",r,t,e),s=g("elementDType",r,t,e),a=g("numElements",r,t,e);return[e.getTensorList(o.id).stack(n,s,a)]}case"TensorListFromTensor":{let o=g("tensor",r,t,e),n=g("elementShape",r,t,e),s=g("elementDType",r,t,e),a=S0(o,n,s);return e.addTensorList(a),[a.idTensor]}case"TensorListConcat":case"TensorListConcatV2":{let o=g("tensorListId",r,t,e),n=e.getTensorList(o.id),s=g("dtype",r,t,e),a=g("elementShape",r,t,e);return[n.concat(s,a)]}case"TensorListPushBack":{let o=g("tensorListId",r,t,e),n=g("tensor",r,t,e),s=e.getTensorList(o.id);return s.pushBack(n),[s.idTensor]}case"TensorListPopBack":{let o=g("tensorListId",r,t,e),n=g("elementShape",r,t,e),s=g("elementDType",r,t,e);return[e.getTensorList(o.id).popBack(n,s)]}case"TensorListSplit":{let o=g("tensor",r,t,e),n=g("elementShape",r,t,e),s=g("lengths",r,t,e),a=v0(o,s,n);return e.addTensorList(a),[a.idTensor]}case"TensorListLength":{let o=g("tensorListId",r,t,e),n=e.getTensorList(o.id);return[at(n.size(),"int32")]}case"TensorListResize":{let o=g("tensorListId",r,t,e),n=g("size",r,t,e),a=e.getTensorList(o.id).resize(n);return e.addTensorList(a),[a.idTensor]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function A0(r,t,e){let[o,n]=g("fusedOps",r,t,e),s=o==="biasadd",a=!s,i=n==="prelu",p=o==="fusedbatchnorm",c=g("numArgs",r,t,e);if(s){if(i&&c!==2)throw new Error("FusedConv2d and DepthwiseConv2d with BiasAdd and Prelu must have two extra arguments: bias and alpha.");if(!i&&s&&c!==1)throw new Error("FusedConv2d and DepthwiseConv2d with BiasAdd must have one extra argument: bias.")}if(p)throw new Error("FusedConv2d and DepthwiseConv2d with FusedBatchNorm is not supported");let l=g("strides",r,t,e),u=Ds(r,t,e),m=g("dataFormat",r,t,e).toUpperCase(),f=g("dilations",r,t,e),[h,x]=g("args",r,t,e);a&&(x=h,h=void 0);let d=g("leakyreluAlpha",r,t,e);return{stride:l,pad:u,dataFormat:m,dilations:f,biasArg:h,preluArg:x,activationFunc:n,leakyreluAlpha:d}}var $0=(r,t,e,o=bt)=>{switch(r.op){case"Conv1D":{let n=g("stride",r,t,e),s=g("pad",r,t,e),a=g("dataFormat",r,t,e).toUpperCase(),i=g("dilation",r,t,e);return[o.conv1d(g("x",r,t,e),g("filter",r,t,e),n,s,a,i)]}case"Conv2D":{let n=g("strides",r,t,e),s=Ds(r,t,e),a=g("dataFormat",r,t,e).toUpperCase(),i=g("dilations",r,t,e);return[o.conv2d(g("x",r,t,e),g("filter",r,t,e),[n[1],n[2]],s,a,[i[1],i[2]])]}case"_FusedConv2D":{let{stride:n,pad:s,dataFormat:a,dilations:i,biasArg:p,preluArg:c,activationFunc:l,leakyreluAlpha:u}=A0(r,t,e);return[o.fused.conv2d({x:g("x",r,t,e),filter:g("filter",r,t,e),strides:[n[1],n[2]],pad:s,dataFormat:a,dilations:[i[1],i[2]],bias:p,activation:l,preluActivationWeights:c,leakyreluAlpha:u})]}case"FusedDepthwiseConv2dNative":{let{stride:n,pad:s,dataFormat:a,dilations:i,biasArg:p,preluArg:c,activationFunc:l,leakyreluAlpha:u}=A0(r,t,e);return[o.fused.depthwiseConv2d({x:g("x",r,t,e),filter:g("filter",r,t,e),strides:[n[1],n[2]],pad:s,dataFormat:a,dilations:[i[1],i[2]],bias:p,activation:l,preluActivationWeights:c,leakyreluAlpha:u})]}case"Conv2DBackpropInput":case"Conv2dTranspose":{let n=g("outputShape",r,t,e),s=g("strides",r,t,e),a=Ds(r,t,e);return[o.conv2dTranspose(g("x",r,t,e),g("filter",r,t,e),n,[s[1],s[2]],a)]}case"DepthwiseConv2dNative":case"DepthwiseConv2d":{let n=g("strides",r,t,e),s=Ds(r,t,e),a=g("dilations",r,t,e),i=g("dataFormat",r,t,e).toUpperCase();return[o.depthwiseConv2d(g("input",r,t,e),g("filter",r,t,e),[n[1],n[2]],s,i,[a[1],a[2]])]}case"Conv3D":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("dataFormat",r,t,e).toUpperCase(),i=g("dilations",r,t,e);return[o.conv3d(g("x",r,t,e),g("filter",r,t,e),[n[1],n[2],n[3]],s,a,[i[1],i[2],i[3]])]}case"AvgPool":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("kernelSize",r,t,e);return[o.avgPool(g("x",r,t,e),[a[1],a[2]],[n[1],n[2]],s)]}case"MaxPool":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("kernelSize",r,t,e);return[o.maxPool(g("x",r,t,e),[a[1],a[2]],[n[1],n[2]],s)]}case"MaxPoolWithArgmax":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("kernelSize",r,t,e),i=g("includeBatchInIndex",r,t,e),{result:p,indexes:c}=o.maxPoolWithArgmax(g("x",r,t,e),[a[1],a[2]],[n[1],n[2]],s,i);return[p,c]}case"AvgPool3D":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("kernelSize",r,t,e);return[o.avgPool3d(g("x",r,t,e),[a[1],a[2],a[3]],[n[1],n[2],n[3]],s)]}case"MaxPool3D":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("kernelSize",r,t,e);return[o.maxPool3d(g("x",r,t,e),[a[1],a[2],a[3]],[n[1],n[2],n[3]],s)]}case"Dilation2D":{let n=g("strides",r,t,e),s=g("pad",r,t,e),a=g("dilations",r,t,e),i=n[1],p=n[2],c=a[1],l=a[2];return[o.dilation2d(g("x",r,t,e),g("filter",r,t,e),[i,p],s,[c,l],"NHWC")]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var C0=(r,t,e,o=bt)=>{switch(r.op){case"Fill":{let n=g("shape",r,t,e),s=g("dtype",r,t,e),a=g("value",r,t,e);return[o.fill(n,a,s)]}case"LinSpace":{let n=g("start",r,t,e),s=g("stop",r,t,e),a=g("num",r,t,e);return[o.linspace(n,s,a)]}case"Multinomial":{let n=g("logits",r,t,e),s=g("numSamples",r,t,e),a=g("seed",r,t,e);return[o.multinomial(n,s,a)]}case"OneHot":{let n=g("indices",r,t,e),s=g("depth",r,t,e),a=g("onValue",r,t,e),i=g("offValue",r,t,e),p=g("dtype",r,t,e);return[o.oneHot(n,s,a,i,p)]}case"Ones":return[o.ones(g("shape",r,t,e),g("dtype",r,t,e))];case"OnesLike":return[o.onesLike(g("x",r,t,e))];case"RandomStandardNormal":return[o.randomStandardNormal(g("shape",r,t,e),g("dtype",r,t,e),g("seed",r,t,e))];case"RandomUniform":return[o.randomUniform(g("shape",r,t,e),g("minval",r,t,e),g("maxval",r,t,e),g("dtype",r,t,e))];case"RandomUniformInt":return[o.randomUniformInt(g("shape",r,t,e),g("minval",r,t,e),g("maxval",r,t,e),g("seed",r,t,e))];case"Range":{let n=g("start",r,t,e),s=g("stop",r,t,e),a=g("step",r,t,e);return[o.range(n,s,a,g("dtype",r,t,e))]}case"TruncatedNormal":{let n=g("shape",r,t,e),s=g("mean",r,t,e),a=g("stdDev",r,t,e),i=g("seed",r,t,e);return[o.truncatedNormal(n,s,a,g("dtype",r,t,e),i)]}case"Zeros":return[o.zeros(g("shape",r,t,e),g("dtype",r,t,e))];case"ZerosLike":return[o.zerosLike(g("x",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function fu(r,t,e){let o=g("boxes",r,t,e),n=g("scores",r,t,e),s=g("maxOutputSize",r,t,e),a=g("iouThreshold",r,t,e),i=g("scoreThreshold",r,t,e),p=g("softNmsSigma",r,t,e);return{boxes:o,scores:n,maxOutputSize:s,iouThreshold:a,scoreThreshold:i,softNmsSigma:p}}var D0=async(r,t,e,o,n=bt)=>{switch(r.op){case"NonMaxSuppressionV5":{let{boxes:s,scores:a,maxOutputSize:i,iouThreshold:p,scoreThreshold:c,softNmsSigma:l}=fu(r,t,e),u=await n.image.nonMaxSuppressionWithScoreAsync(s,a,i,p,c,l);return[u.selectedIndices,u.selectedScores]}case"NonMaxSuppressionV4":{let{boxes:s,scores:a,maxOutputSize:i,iouThreshold:p,scoreThreshold:c}=fu(r,t,e),l=g("padToMaxOutputSize",r,t,e),u=await n.image.nonMaxSuppressionPaddedAsync(s,a,i,p,c,l);return[u.selectedIndices,u.validOutputs]}case"NonMaxSuppressionV3":case"NonMaxSuppressionV2":{let{boxes:s,scores:a,maxOutputSize:i,iouThreshold:p,scoreThreshold:c}=fu(r,t,e);return[await n.image.nonMaxSuppressionAsync(s,a,i,p,c)]}case"Where":{let s=n.cast(g("condition",r,t,e),"bool"),a=[await n.whereAsync(s)];return s.dispose(),a}case"ListDiff":return n.setdiff1dAsync(g("x",r,t,e),g("y",r,t,e));default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var F0=(r,t,e,o=bt)=>{switch(r.op){case"LowerBound":{let n=g("sortedSequence",r,t,e),s=g("values",r,t,e);return[o.lowerBound(n,s)]}case"TopKV2":{let n=g("x",r,t,e),s=g("k",r,t,e),a=g("sorted",r,t,e),i=o.topk(n,s,a);return[i.values,i.indices]}case"UpperBound":{let n=g("sortedSequence",r,t,e),s=g("values",r,t,e);return[o.upperBound(n,s)]}case"Unique":{let n=g("x",r,t,e),s=o.unique(n);return[s.values,s.indices]}case"UniqueV2":{let n=g("x",r,t,e),s=g("axis",r,t,e),a=o.unique(n,s);return[a.values,a.indices]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var _0=(r,t,e,o=bt)=>{switch(r.op){case"Const":return t[r.name];case"PlaceholderWithDefault":let n=g("default",r,t,e);return[qt(r.name,t,e)||n];case"Placeholder":return[qt(r.name,t,e)];case"Identity":case"StopGradient":case"FakeQuantWithMinMaxVars":{let l=g("x",r,t,e);return[Xe(l)]}case"IdentityN":return g("x",r,t,e).map(l=>Xe(l));case"Snapshot":let s=g("x",r,t,e);return[Xe(s)];case"Shape":return[o.tensor1d(g("x",r,t,e).shape,"int32")];case"ShapeN":return g("x",r,t,e).map(l=>o.tensor1d(l.shape));case"Size":return[o.scalar(g("x",r,t,e).size,"int32")];case"Rank":return[o.scalar(g("x",r,t,e).rank,"int32")];case"NoOp":return[o.scalar(1)];case"Print":let a=g("x",r,t,e),i=g("data",r,t,e),p=g("message",r,t,e),c=g("summarize",r,t,e);console.warn("The graph has a tf.print() operation,usually used for debugging, which slows down performance."),console.log(p);for(let l=0;l<i.length;l++)console.log(Array.prototype.slice.call(i[l].dataSync()).slice(0,c));return[a];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var ec=class{get id(){return this.handle.id}constructor(t,e){this.keyDType=t,this.valueDType=e,this.handle=at(0),this.tensorMap=new Map,de(this.handle)}clearAndClose(){this.tensorMap.forEach(t=>t.dispose()),this.tensorMap.clear(),this.handle.dispose()}size(){return this.tensorMap.size}tensorSize(){return at(this.size(),"int32")}async import(t,e){this.checkKeyAndValueTensor(t,e);let o=await t.data();return this.tensorMap.forEach(n=>n.dispose()),this.tensorMap.clear(),ct(()=>{let n=De(e),s=o.length,a=n.length;w.assert(s===a,()=>"The number of elements doesn't match, keys has "+"".concat(s," elements, the values has ").concat(a," ")+"elements.");for(let i=0;i<s;i++){let p=o[i],c=n[i];de(c),this.tensorMap.set(p,c)}return this.handle})}async find(t,e){this.checkKeyAndValueTensor(t,e);let o=await t.data();return ct(()=>{let n=[];for(let s=0;s<o.length;s++){let a=o[s],i=this.findWithDefault(a,e);n.push(i)}return ce(n)})}findWithDefault(t,e){let o=this.tensorMap.get(t);return o??e}checkKeyAndValueTensor(t,e){if(t.dtype!==this.keyDType)throw new Error("Expect key dtype ".concat(this.keyDType,", but got ")+"".concat(t.dtype));if(e.dtype!==this.valueDType)throw new Error("Expect value dtype ".concat(this.valueDType,", but got ")+"".concat(e.dtype))}};/**
 * @license
 * Copyright 2020 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var O0=async(r,t,e,o)=>{switch(r.op){case"HashTable":case"HashTableV2":{let n=o.getHashTableHandleByName(r.name);if(n!=null)return[n];{let s=g("keyDType",r,t,e),a=g("valueDType",r,t,e),i=new ec(s,a);return o.addHashTable(r.name,i),[i.handle]}}case"InitializeTable":case"InitializeTableV2":case"LookupTableImport":case"LookupTableImportV2":{let n=g("tableHandle",r,t,e,o),s=g("keys",r,t,e),a=g("values",r,t,e);return[await o.getHashTableById(n.id).import(s,a)]}case"LookupTableFind":case"LookupTableFindV2":{let n=g("tableHandle",r,t,e,o),s=g("keys",r,t,e),a=g("defaultValue",r,t,e);return[await o.getHashTableById(n.id).find(s,a)]}case"LookupTableSize":case"LookupTableSizeV2":{let n=g("tableHandle",r,t,e,o);return[o.getHashTableById(n.id).tensorSize()]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var R0=(r,t,e,o=bt)=>{switch(r.op){case"ResizeBilinear":{let n=g("images",r,t,e),s=g("size",r,t,e),a=g("alignCorners",r,t,e),i=g("halfPixelCenters",r,t,e);return[o.image.resizeBilinear(n,[s[0],s[1]],a,i)]}case"ResizeNearestNeighbor":{let n=g("images",r,t,e),s=g("size",r,t,e),a=g("alignCorners",r,t,e),i=g("halfPixelCenters",r,t,e);return[o.image.resizeNearestNeighbor(n,[s[0],s[1]],a,i)]}case"CropAndResize":{let n=g("image",r,t,e),s=g("boxes",r,t,e),a=g("boxInd",r,t,e),i=g("cropSize",r,t,e),p=g("method",r,t,e),c=g("extrapolationValue",r,t,e);return[o.image.cropAndResize(n,s,a,i,p,c)]}case"ImageProjectiveTransformV3":{let n=g("images",r,t,e),s=g("transforms",r,t,e),a=g("outputShape",r,t,e),i=g("fillValue",r,t,e),p=g("interpolation",r,t,e),c=g("fillMode",r,t,e);return[o.image.transform(n,s,p.toLowerCase(),c.toLowerCase(),i,a)]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var M0=(r,t,e,o=bt)=>{switch(r.op){case"Equal":return[o.equal(g("a",r,t,e),g("b",r,t,e))];case"NotEqual":return[o.notEqual(g("a",r,t,e),g("b",r,t,e))];case"Greater":return[o.greater(g("a",r,t,e),g("b",r,t,e))];case"GreaterEqual":return[o.greaterEqual(g("a",r,t,e),g("b",r,t,e))];case"Less":return[o.less(g("a",r,t,e),g("b",r,t,e))];case"LessEqual":return[o.lessEqual(g("a",r,t,e),g("b",r,t,e))];case"LogicalAnd":return[o.logicalAnd(g("a",r,t,e),g("b",r,t,e))];case"LogicalNot":return[o.logicalNot(g("a",r,t,e))];case"LogicalOr":return[o.logicalOr(g("a",r,t,e),g("b",r,t,e))];case"Select":case"SelectV2":return[o.where(g("condition",r,t,e),g("a",r,t,e),g("b",r,t,e))];case"BitwiseAnd":return[o.bitwiseAnd(g("a",r,t,e),g("b",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var P0=(r,t,e,o=bt)=>{switch(r.op){case"BatchMatMul":case"BatchMatMulV2":case"MatMul":return[o.matMul(g("a",r,t,e),g("b",r,t,e),g("transposeA",r,t,e),g("transposeB",r,t,e))];case"Einsum":return[o.einsum(g("equation",r,t,e),...g("tensors",r,t,e))];case"Transpose":return[o.transpose(g("x",r,t,e),g("perm",r,t,e))];case"_FusedMatMul":let[n,s]=g("fusedOps",r,t,e),a=n==="biasadd",i=s==="prelu",p=g("numArgs",r,t,e),c=g("leakyreluAlpha",r,t,e);if(a){if(i&&p!==2)throw new Error("Fused MatMul with BiasAdd and Prelu must have two extra arguments: bias and alpha.");if(!i&&p!==1)throw new Error("Fused MatMul with BiasAdd must have one extra argument: bias.")}let[l,u]=g("args",r,t,e);return[o.fused.matMul({a:g("a",r,t,e),b:g("b",r,t,e),transposeA:g("transposeA",r,t,e),transposeB:g("transposeB",r,t,e),bias:l,activation:s,preluActivationWeights:u,leakyreluAlpha:c})];case"MatrixBandPart":return[o.linalg.bandPart(g("a",r,t,e),g("numLower",r,t,e),g("numUpper",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var B0=(r,t,e,o=bt)=>{switch(r.op){case"EuclideanNorm":return[o.euclideanNorm(g("x",r,t,e),g("axis",r,t,e),g("keepDims",r,t,e))];case"FusedBatchNorm":case"FusedBatchNormV2":return[o.batchNorm(g("x",r,t,e),g("mean",r,t,e),g("variance",r,t,e),g("offset",r,t,e),g("scale",r,t,e),g("epsilon",r,t,e))];case"FusedBatchNormV3":return[o.batchNorm(g("x",r,t,e),g("mean",r,t,e),g("variance",r,t,e),g("offset",r,t,e),g("scale",r,t,e),g("epsilon",r,t,e))];case"LRN":return[o.localResponseNormalization(g("x",r,t,e),g("radius",r,t,e),g("bias",r,t,e),g("alpha",r,t,e),g("beta",r,t,e))];case"Softmax":return[o.softmax(g("x",r,t,e))];case"LogSoftmax":return[o.logSoftmax(g("x",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2022 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var V0=(r,t,e,o=bt)=>{switch(r.op){case"RaggedGather":{let{outputNestedSplits:n,outputDenseValues:s}=o.raggedGather(g("paramsNestedSplits",r,t,e),g("paramsDenseValues",r,t,e),g("indices",r,t,e),g("outputRaggedRank",r,t,e));return n.concat(s)}case"RaggedRange":{let{rtNestedSplits:n,rtDenseValues:s}=o.raggedRange(g("starts",r,t,e),g("limits",r,t,e),g("splits",r,t,e));return[n,s]}case"RaggedTensorToTensor":return[o.raggedTensorToTensor(g("shape",r,t,e),g("values",r,t,e),g("defaultValue",r,t,e),g("rowPartitionTensors",r,t,e),g("rowPartitionTypes",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var z0=(r,t,e,o=bt)=>{switch(r.op){case"Max":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.max(g("x",r,t,e),i,p)]}case"Mean":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.mean(g("x",r,t,e),i,p)]}case"Min":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.min(g("x",r,t,e),i,p)]}case"Sum":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.sum(g("x",r,t,e),i,p)]}case"All":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.all(g("x",r,t,e),i,p)]}case"Any":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.any(g("x",r,t,e),i,p)]}case"ArgMax":{let i=g("axis",r,t,e);return[o.argMax(g("x",r,t,e),i)]}case"ArgMin":{let i=g("axis",r,t,e);return[o.argMin(g("x",r,t,e),i)]}case"Prod":{let i=g("axis",r,t,e),p=g("keepDims",r,t,e);return[o.prod(g("x",r,t,e),i,p)]}case"Cumprod":{let i=g("axis",r,t,e),p=g("exclusive",r,t,e),c=g("reverse",r,t,e);return[o.cumprod(g("x",r,t,e),i,p,c)]}case"Cumsum":{let i=g("axis",r,t,e),p=g("exclusive",r,t,e),c=g("reverse",r,t,e);return[o.cumsum(g("x",r,t,e),i,p,c)]}case"Bincount":let n=g("x",r,t,e),s=g("weights",r,t,e),a=g("size",r,t,e);return[o.bincount(n,s,a)];case"DenseBincount":{let i=g("x",r,t,e),p=g("weights",r,t,e),c=g("size",r,t,e),l=g("binaryOutput",r,t,e);return[o.denseBincount(i,p,c,l)]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var L0=(r,t,e,o=bt)=>{switch(r.op){case"ConcatV2":case"Concat":{let n=g("n",r,t,e),s=g("axis",r,t,e),a=g("tensors",r,t,e);return a=a.slice(0,n),[o.concat(a,s)]}case"Gather":{let n=g("x",r,t,e),s=g("indices",r,t,e);return[o.gather(n,o.cast(s,"int32"),0)]}case"GatherV2":{let n=g("axis",r,t,e),s=g("batchDims",r,t,e),a=g("x",r,t,e),i=g("indices",r,t,e);return[o.gather(a,o.cast(i,"int32"),n,s)]}case"Reverse":{let n=g("dims",r,t,e),s=[];for(let i=0;i<n.length;i++)n[i]&&s.push(i);let a=g("x",r,t,e);return[o.reverse(a,s)]}case"ReverseV2":{let n=g("axis",r,t,e),s=g("x",r,t,e);return[o.reverse(s,n)]}case"Slice":{let n=g("begin",r,t,e),s=g("size",r,t,e);return[o.slice(g("x",r,t,e),n,s)]}case"StridedSlice":{let n=g("begin",r,t,e),s=g("end",r,t,e),a=g("strides",r,t,e),i=g("beginMask",r,t,e),p=g("endMask",r,t,e),c=g("ellipsisMask",r,t,e),l=g("newAxisMask",r,t,e),u=g("shrinkAxisMask",r,t,e),m=g("x",r,t,e);return[o.stridedSlice(m,n,s,a,i,p,c,l,u)]}case"Pack":return ct(()=>{let n=g("axis",r,t,e),s=g("tensors",r,t,e),a=s[0].shape,i=o.squeeze(s[0]).shape,p=s.map(c=>{let l=w.arraysEqual(c.shape,a);if(!l&&!w.arraysEqual(o.squeeze(c).shape,i))throw new Error("the input tensors shape does not match");return l?c:o.reshape(c,a)});return[o.stack(p,n)]});case"Unpack":{let n=g("axis",r,t,e),s=g("tensor",r,t,e);return o.unstack(s,n)}case"Tile":{let n=g("reps",r,t,e);return[o.tile(g("x",r,t,e),n)]}case"Split":case"SplitV":{let n=g("axis",r,t,e),s=g("numOrSizeSplits",r,t,e),a=g("x",r,t,e);return o.split(a,s,n)}case"ScatterNd":{let n=g("indices",r,t,e),s=g("values",r,t,e),a=g("shape",r,t,e);return[o.scatterND(n,s,a)]}case"GatherNd":{let n=g("x",r,t,e),s=g("indices",r,t,e);return[o.gatherND(n,s)]}case"SparseToDense":{let n=g("sparseIndices",r,t,e),s=g("outputShape",r,t,e),a=g("sparseValues",r,t,e),i=g("defaultValue",r,t,e);return[o.sparseToDense(n,a,s,a.dtype===i.dtype?i:o.cast(i,a.dtype))]}case"TensorScatterUpdate":{let n=g("indices",r,t,e),s=g("values",r,t,e),a=g("tensor",r,t,e);return[o.tensorScatterUpdate(a,n,s)]}default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var G0=(r,t,e,o=bt)=>{switch(r.op){case"SparseFillEmptyRows":{let{outputIndices:n,outputValues:s,emptyRowIndicator:a,reverseIndexMap:i}=o.sparse.sparseFillEmptyRows(g("indices",r,t,e),g("values",r,t,e),g("denseShape",r,t,e),g("defaultValue",r,t,e));return[n,s,a,i]}case"SparseReshape":{let{outputIndices:n,outputShape:s}=o.sparse.sparseReshape(g("inputIndices",r,t,e),g("inputShape",r,t,e),g("newShape",r,t,e));return[n,s]}case"SparseSegmentMean":return[o.sparse.sparseSegmentMean(g("data",r,t,e),g("indices",r,t,e),g("segmentIds",r,t,e))];case"SparseSegmentSum":return[o.sparse.sparseSegmentSum(g("data",r,t,e),g("indices",r,t,e),g("segmentIds",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var W0=(r,t,e,o=bt)=>{switch(r.op){case"FFT":return[o.fft(g("x",r,t,e))];case"IFFT":return[o.ifft(g("x",r,t,e))];case"RFFT":return[o.rfft(g("x",r,t,e))];case"IRFFT":return[o.irfft(g("x",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2021 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var q0=(r,t,e,o=bt)=>{switch(r.op){case"StaticRegexReplace":return[o.string.staticRegexReplace(g("input",r,t,e),g("pattern",r,t,e),g("rewrite",r,t,e),g("replaceGlobal",r,t,e))];case"StringNGrams":{let{nGrams:n,nGramsSplits:s}=o.string.stringNGrams(g("data",r,t,e),g("dataSplits",r,t,e),g("separator",r,t,e),g("nGramWidths",r,t,e),g("leftPad",r,t,e),g("rightPad",r,t,e),g("padWidth",r,t,e),g("preserveShortSequences",r,t,e));return[n,s]}case"StringSplit":{let{indices:n,values:s,shape:a}=o.string.stringSplit(g("input",r,t,e),g("delimiter",r,t,e),g("skipEmpty",r,t,e));return[n,s,a]}case"StringToHashBucketFast":return[o.string.stringToHashBucketFast(g("input",r,t,e),g("numBuckets",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var H0=(r,t,e,o=bt)=>{switch(r.op){case"Cast":return[o.cast(g("x",r,t,e),g("dtype",r,t,e))];case"ExpandDims":{let n=g("axis",r,t,e);return[o.expandDims(g("x",r,t,e),n)]}case"Squeeze":{let n=g("axis",r,t,e);return[o.squeeze(g("x",r,t,e),n)]}case"Reshape":return[o.reshape(g("x",r,t,e),g("shape",r,t,e))];case"EnsureShape":return[o.ensureShape(g("x",r,t,e),g("shape",r,t,e))];case"MirrorPad":return[o.mirrorPad(g("x",r,t,e),g("padding",r,t,e),g("mode",r,t,e))];case"PadV2":case"Pad":return[o.pad(g("x",r,t,e),g("padding",r,t,e),g("constantValue",r,t,e))];case"SpaceToBatchND":{let n=g("blockShape",r,t,e),s=g("paddings",r,t,e);return[o.spaceToBatchND(g("x",r,t,e),n,s)]}case"BatchToSpaceND":{let n=g("blockShape",r,t,e),s=g("crops",r,t,e);return[o.batchToSpaceND(g("x",r,t,e),n,s)]}case"DepthToSpace":{let n=g("blockSize",r,t,e),s=g("dataFormat",r,t,e).toUpperCase();return[o.depthToSpace(g("x",r,t,e),n,s)]}case"BroadcastTo":return[o.broadcastTo(g("x",r,t,e),g("shape",r,t,e))];case"BroadcastArgs":return[o.broadcastArgs(g("s0",r,t,e),g("s1",r,t,e))];default:throw TypeError("Node type ".concat(r.op," is not implemented"))}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function du(r,t,e,o,n=ct){let s=((a,i,p)=>{switch(a.category){case"arithmetic":return n(()=>N0(a,i,p));case"basic_math":return n(()=>w0(a,i,p));case"control":return E0(a,i,p);case"convolution":return n(()=>$0(a,i,p));case"creation":return n(()=>C0(a,i,p));case"dynamic":return D0(a,i,p);case"evaluation":return n(()=>F0(a,i,p));case"image":return n(()=>R0(a,i,p));case"graph":return n(()=>_0(a,i,p));case"logical":return n(()=>M0(a,i,p));case"matrices":return n(()=>P0(a,i,p));case"normalization":return n(()=>B0(a,i,p));case"ragged":return n(()=>V0(a,i,p));case"reduction":return n(()=>z0(a,i,p));case"slice_join":return n(()=>L0(a,i,p));case"sparse":return n(()=>G0(a,i,p));case"spectral":return n(()=>W0(a,i,p));case"string":return n(()=>q0(a,i,p));case"transformation":return n(()=>H0(a,i,p));case"hash_table":return O0(a,i,p,o);case"custom":let c=zp(a.op);if(c&&c.customExecutor)return c.customExecutor(new Jp(a,i,p));throw TypeError("Custom op ".concat(a.op," is not registered."));default:throw TypeError("Unknown op '".concat(a.op,"'. File an issue at ")+"https://github.com/tensorflow/tfjs/issues so we can add it, or register a custom execution with tf.registerOp()")}})(r,t,e);return w.isPromise(s)?s.then(a=>[].concat(a)):[].concat(s)}var _s=class{constructor(t={},e={},o={},n={},s){this.weightMap=t,this.tensorArrayMap=e,this.tensorListMap=o,this.functionMap=n,this.parseNodeNameCache=s,this.rootContext={id:0,frameName:"",iterationId:0},this.contexts=[this.rootContext],this.lastId=0,this.generateCurrentContextIds()}newFrame(t,e){return{id:t,frameName:e,iterationId:0}}set currentContext(t){this.contexts!==t&&(this.contexts=t,this.generateCurrentContextIds())}get currentContext(){return this.contexts}get currentContextId(){return this._currentContextIds[0]}get currentContextIds(){return this._currentContextIds}generateCurrentContextIds(){let t=[];for(let e=0;e<this.contexts.length-1;e++){let o=this.contexts.slice(0,this.contexts.length-e);t.push(this.contextIdforContexts(o))}t.push(""),this._currentContextIds=t}contextIdforContexts(t){return t?t.map(e=>e.id===0&&e.iterationId===0?"":"".concat(e.frameName,"-").concat(e.iterationId)).join("/"):""}enterFrame(t){this.contexts&&(this.lastId++,this.contexts=this.contexts.slice(),this.contexts.push(this.newFrame(this.lastId,t)),this._currentContextIds.unshift(this.contextIdforContexts(this.contexts)))}exitFrame(){if(this.contexts&&this.contexts.length>1)this.contexts=this.contexts.slice(),this.contexts.splice(-1),this.currentContextIds.shift();else throw new Error("Cannot exit frame, the context is empty")}nextIteration(){if(this.contexts&&this.contexts.length>0){this.contexts=this.contexts.slice(),this.lastId++;let t=Object.assign({},this.contexts[this.contexts.length-1]);t.iterationId+=1,t.id=this.lastId,this.contexts.splice(-1,1,t),this._currentContextIds.splice(0,1,this.contextIdforContexts(this.contexts))}else throw new Error("Cannot increase frame iteration, the context is empty")}getWeight(t){return this.weightMap[t]}addTensorArray(t){this.tensorArrayMap[t.id]=t}getTensorArray(t){return this.tensorArrayMap[t]}addTensorList(t){this.tensorListMap[t.id]=t}getTensorList(t){return this.tensorListMap[t]}dispose(t){for(let e in this.tensorArrayMap)this.tensorArrayMap[e].clearAndClose(t);for(let e in this.tensorListMap)this.tensorListMap[e].clearAndClose(t)}};/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */function hu(r,t,e,o){let n=new Set,s=[],a=null,i=null,p=new Set,c=new Set(Object.keys(r).map(m=>le(m)[0]));o=o||[];let l=new Set(o.map(m=>le(m.name)[0])),u=[...t];for(;u.length>0;){let m=u.pop();if((Kr(m)||xC(m)||bC(m))&&a==null&&(a=m,i=a.children.map(f=>f.name).filter(f=>n.has(f))),n.add(m.name),e[m.name]==null&&!c.has(m.name)&&!l.has(m.name)){if(m.inputs.length===0){s.push(m.name);continue}m.inputs.forEach(f=>{p.has(f.name)||(p.add(f.name),u.push(f))})}}return{inputs:r,outputs:t,usedNodes:n,missingInputs:s,dynamicNode:a,syncInputs:i}}function U0(r,t){let{usedNodes:e,inputs:o}=t,n=Object.keys(o).map(d=>le(d)[0]).map(d=>r.nodes[d]),s=r.initNodes||[],a=d=>e.has(typeof d=="string"?d:d.name);function i(d){return[...new Map(d.map(b=>[b.name,b])).values()]}let p=i([...n,...r.weights,...s]).filter(a),c=i([...p,...Object.values(r.nodes)]).filter(a),l=new Map(c.map(d=>[d.name,d])),u={};for(let d of c){u[d.name]=u[d.name]||0;for(let b of d.children)a(b)||(u[b.name]=Number.POSITIVE_INFINITY),u[b.name]=(u[b.name]||0)+1}let m=Object.entries(u).filter(([,d])=>d===0).map(([d])=>d),f=[...m];for(;m.length>0;){let d=m.pop(),b=l.get(d);for(let k of b.children.filter(a))--u[k.name]===0&&(f.push(k.name),m.push(k.name))}let h=f.map(d=>l.get(d)),x=fC(h,p);return dC(x,p),x}function fC(r,t){let e=new Map(r.map(a=>[a.name,a])),o=t.map(a=>a.name),n=new Set(o);for(;o.length>0;){let a=o.pop(),i=e.get(a);for(let p of i.children)!e.has(p.name)||n.has(p.name)||(n.add(p.name),o.push(p.name))}return r.filter(a=>n.has(a.name))}var on=class extends Error{constructor(t){super("NodesExecutionOrderError: ".concat(t))}};function dC(r,t){let e=new Map(r.map((i,p)=>[i.name,p])),o=new Set(t.map(i=>i.name)),n=i=>o.has(typeof i=="string"?i:i.name),s=new Set(r.map(i=>i.name)),a=i=>s.has(typeof i=="string"?i:i.name);for(let i of r){for(let p of i.children.filter(a)){if(!e.has(p.name))throw new on("Child ".concat(p.name," of node ").concat(i.name," is unreachable."));if(e.get(i.name)>e.get(p.name))throw new on("Node ".concat(i.name," is scheduled to run after its child ").concat(p.name,"."))}if(!n(i))for(let p of i.inputs){if(!e.has(p.name))throw new on("Input ".concat(p.name," of node ").concat(i.name," is unreachable."));if(e.get(p.name)>e.get(i.name))throw new on("Node ".concat(i.name," is scheduled to run before its input ").concat(p.name,"."))}}}function K0(r){let t=new Map(r.map((i,p)=>[i.name,p])),e=Number.MAX_SAFE_INTEGER,o=r.map((i,p)=>Kr(i)?e:p),n=i=>{let p=o[t.get(i.name)];return p??-1},s=r.map((i,p)=>i.children.map(n).reduce((c,l)=>Math.max(c,l),o[p])),a=new Map;for(let i=0;i<r.length;++i){let p=s[i];if(p===e)continue;let c=r[i],l=r[p];a.has(l.name)||a.set(l.name,[]),a.get(l.name).push(c)}return a}var hC=new Set(["Switch","Merge","Enter","Exit","NextIteration","StatelessIf","StatelessWhile","if","While"]),gC=new Set(["NonMaxSuppressionV2","NonMaxSuppressionV3","NonMaxSuppressionV5","Where"]),yC=new Set(["HashTable","HashTableV2","LookupTableImport","LookupTableImportV2","LookupTableFind","LookupTableFindV2","LookupTableSize","LookupTableSizeV2"]);function Kr(r){return hC.has(r.op)}function xC(r){return gC.has(r.op)}function bC(r){return yC.has(r.op)}/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var Os=class r{get weightIds(){return this.parent?this.parent.weightIds:this._weightIds}get functionExecutorMap(){return this.parent?this.parent.functionExecutorMap:this._functionExecutorMap}get weightMap(){return this.parent?this.parent.weightMap:this._weightMap}set weightMap(t){let e=Object.keys(t).map(o=>t[o].map(n=>n.id));this._weightIds=[].concat(...e),this._weightMap=t}set resourceManager(t){this._resourceManager=t}get inputs(){return this._inputs.map(t=>({name:t.name,shape:t.attrParams.shape?t.attrParams.shape.value:void 0,dtype:t.attrParams.dtype?t.attrParams.dtype.value:void 0}))}get outputs(){return this._outputs.map(t=>({name:t.name,shape:t.attrParams.shape?t.attrParams.shape.value:void 0,dtype:t.attrParams.dtype?t.attrParams.dtype.value:void 0}))}get inputNodes(){return this._inputs.map(t=>t.signatureKey||t.name)}get outputNodes(){return this._outputs.map(t=>{let e=t.signatureKey||t.name;return t.defaultOutput?"".concat(e,":").concat(t.defaultOutput):e})}get functions(){return Object.keys(this._functions).reduce((t,e)=>(t[e]=this._functions[e].signature,t),{})}constructor(t,e){this.graph=t,this.parent=e,this.compiledMap=new Map,this.parseNodeNameCache=new Map,this._weightMap={},this.SEPARATOR=",",this._functions={},this._functionExecutorMap={},this.keepIntermediateTensors=!1,this._outputs=t.outputs,this._inputs=t.inputs,this._initNodes=t.initNodes,this._signature=t.signature,this._functions=t.functions,t.functions!=null&&Object.keys(t.functions).forEach(o=>{this._functionExecutorMap[o]=new r(t.functions[o],this)})}getCompilationKey(t,e){let o=t.map(s=>s.name).sort(),n=e.map(s=>s.name).sort();return o.join(this.SEPARATOR)+"--"+n.join(this.SEPARATOR)}compile(t,e){let o=hu(t,e,this.weightMap,this._initNodes),{missingInputs:n,dynamicNode:s,syncInputs:a}=o;if(s!=null)throw new Error("This execution contains the node '".concat(s.name,"', which has ")+"the dynamic op '".concat(s.op,"'. Please use ")+"model.executeAsync() instead. Alternatively, to avoid the "+"dynamic ops, specify the inputs [".concat(a,"]"));if(n.length>0){let c=e.map(u=>u.name),l=Object.keys(t);throw new Error("Cannot compute the outputs [".concat(c,"] from the provided inputs ")+"[".concat(l,"]. Missing the following inputs: [").concat(n,"]"))}let i=U0(this.graph,o),p=K0(i);return{orderedNodes:i,nodeLiveUntilMap:p}}cloneAndKeepTensor(t){if(t==null)return null;let e=t.clone();return de(e),e}cloneTensorList(t){return t?t.map(o=>this.cloneAndKeepTensor(o)):null}cloneTensorMap(t){return Object.fromEntries(Object.entries(t).map(([e,o])=>[e,this.cloneTensorList(o)]))}execute(t,e){this.disposeIntermediateTensors(),t=this.mapInputs(t);let o=Object.keys(t).sort();this.checkInputs(t),this.checkInputShapeAndType(t),e=this.mapOutputs(e),this.checkOutputs(e);let n=o.map(m=>this.graph.nodes[le(m)[0]]),s=e.map(m=>le(m)[0]),a=new Set(s),i=s.map(m=>this.graph.nodes[m]);i.length===0&&(i=this._outputs);let p=this.getCompilationKey(n,i),c=this.compiledMap.get(p);c==null&&(c=this.compile(t,i),this.compiledMap.set(p,c));try{this.keepIntermediateTensors=rt().getBool("KEEP_INTERMEDIATE_TENSORS")}catch(m){this.keepIntermediateTensors=!1,console.warn(m.message)}let l={},u={};return ct(()=>{let m=new _s(this.weightMap,l,u,this.functionExecutorMap,this.parseNodeNameCache),f=Object.assign({},this.weightMap);this.keepIntermediateTensors&&(this.clonedTensorsMap=this.cloneTensorMap(this.weightMap)),Object.keys(t).forEach(b=>{let[k,I]=le(b,m),v=[];v[I]=t[b],f[k]=v,this.keepIntermediateTensors&&(this.clonedTensorsMap[k]=this.cloneTensorList(v))});let h=this.getFrozenTensorIds(f),{orderedNodes:x,nodeLiveUntilMap:d}=c;for(let b of x){if(f[b.name])continue;let k=du(b,f,m,this._resourceManager);if(w.isPromise(k))throw new Error("The execution of the op '".concat(b.op,"' returned a promise. ")+"Please use model.executeAsync() instead.");f[b.name]=k,this.keepIntermediateTensors&&(this.clonedTensorsMap[b.name]=this.cloneTensorList(k)),this.checkTensorForDisposalWithNodeLiveUntilInfo(b,f,m,h,a,d.get(b.name))}return this.parent==null&&m.dispose(h),e.map(b=>qt(b,f,m))})}getFrozenTensorIds(t){let e=[].concat.apply([],Object.keys(t).map(o=>t[o]).map(o=>o.map(n=>n.id)));return new Set(e)}checkTensorForDisposal(t,e,o,n,s,a,i){if(!(Kr(e)||a.has(t))){for(let p of o[t])p!=null&&(i[p.id]=(i[p.id]||0)+e.children.length);for(let p of e.inputs){if(Kr(p))continue;let c=Ul(p.name,o,n);if(c!=null)for(let l of c){if(!l||l.kept||s.has(l.id))continue;let u=i[l.id];u===1?(l.dispose(),delete i[l.id]):u!=null&&i[l.id]--}}}}checkTensorForDisposalWithNodeLiveUntilInfo(t,e,o,n,s,a){function i(p){return Kr(p)||s.has(p.name)}if(!(Kr(t)||a==null))for(let p of a){if(i(p))continue;let c=Ul(p.name,e,o);for(let l of c)!l||l.kept||n.has(l.id)||l.dispose()}}async executeAsync(t,e){return this._executeAsync(t,e)}disposeIntermediateTensors(){this.clonedTensorsMap&&(Object.values(this.clonedTensorsMap).forEach(t=>{for(let e of t)e&&!e.isDisposed&&e.dispose()}),this.clonedTensorsMap=null)}getIntermediateTensors(){return this.clonedTensorsMap}async _executeAsync(t,e,o=!1,n={},s={}){this.disposeIntermediateTensors(),o||(t=this.mapInputs(t),this.checkInputs(t),this.checkInputShapeAndType(t),e=this.mapOutputs(e),this.checkOutputs(e));try{this.keepIntermediateTensors=rt().getBool("KEEP_INTERMEDIATE_TENSORS")}catch(m){this.keepIntermediateTensors=!1,console.warn(m.message)}let a=new _s(this.weightMap,n,s,this.functionExecutorMap,this.parseNodeNameCache);this.keepIntermediateTensors&&(this.clonedTensorsMap=this.cloneTensorMap(this.weightMap));let i=await this.executeWithControlFlow(t,a,e,o),p=e.map(m=>qt(m,i,a)),c=p.map(m=>m.id),l=Object.keys(t).map(m=>t[m].id),u=new Set([...c,...l,...this.weightIds]);return Object.values(i).forEach(m=>{m.forEach(f=>{f&&!f.isDisposed&&!u.has(f.id)&&f.dispose()})}),this.parent==null&&a.dispose(u),p}async executeFunctionAsync(t,e,o){let n=t.reduce((s,a,i)=>(s[this.inputs[i].name]=a,s),{});return this._executeAsync(n,this.outputNodes,!0,e,o)}async executeWithControlFlow(t,e,o,n){let s=Object.keys(t),a=s.map(v=>this.graph.nodes[le(v)[0]]),i=o.map(v=>le(v)[0]),p=new Set(i),c=i.map(v=>this.graph.nodes[v]);c.length===0&&(c=this._outputs);let{usedNodes:l,missingInputs:u,dynamicNode:m,syncInputs:f}=hu(t,c,this.weightMap,this._initNodes),h=[...a,...this.graph.weights,...this._initNodes||[]].map(v=>({node:v,contexts:e.currentContext})),x=Object.assign({},this.weightMap);Object.keys(t).forEach(v=>{let[E,A]=le(v),$=[];$[A]=t[v],x[E]=$});let d={},b=this.getFrozenTensorIds(x),k={};for(;h.length>0;){let v=this.processStack(a,h,e,x,k,b,p,d,l);await Promise.all(v)}m==null&&!n&&console.warn("This model execution did not contain any nodes with control flow or dynamic output shapes. You can use model.execute() instead.");let I=c.filter(v=>!Kr(v)&&!qt(v.name,x,e)).map(v=>v.name);if(I.length>0){let v="";throw m!=null&&(v="Alternatively, to avoid the dynamic ops, use model.execute() "+"and specify the inputs [".concat(f,"]")),new Error("Cannot compute the outputs [".concat(I,"] from the provided ")+"inputs [".concat(s,"]. Consider providing the following inputs: ")+"[".concat(u,"]. ").concat(v))}return x}processStack(t,e,o,n,s,a,i,p,c){let l=[];for(;e.length>0;){let u=e.pop();o.currentContext=u.contexts;let m="";if(u.node.op==="Enter"&&g("isConstant",u.node,n,o)&&([m]=je(u.node.name,o)),n[u.node.name]==null){let f=du(u.node,n,o,this._resourceManager);m||([m]=je(u.node.name,o));let h=o.currentContext;w.isPromise(f)?l.push(f.then(x=>(n[m]=x,this.keepIntermediateTensors&&(this.clonedTensorsMap[m]=this.cloneTensorList(x)),o.currentContext=h,this.checkTensorForDisposal(m,u.node,n,o,a,i,p),this.processChildNodes(u.node,e,o,n,s,c),x))):(n[m]=f,this.keepIntermediateTensors&&(this.clonedTensorsMap[m]=this.cloneTensorList(f)),this.checkTensorForDisposal(m,u.node,n,o,a,i,p),this.processChildNodes(u.node,e,o,n,s,c))}else this.processChildNodes(u.node,e,o,n,s,c)}return l}processChildNodes(t,e,o,n,s,a){t.children.forEach(i=>{let[p]=je(i.name,o);s[p]||!a.has(i.name)||(i.op==="Merge"?i.inputNames.some(c=>!!qt(c,n,o))&&(s[p]=!0,e.push({contexts:o.currentContext,node:i})):i.inputNames.every(c=>!!qt(c,n,o))&&(s[p]=!0,e.push({contexts:o.currentContext,node:i})))})}dispose(){Object.keys(this.weightMap).forEach(t=>this.weightMap[t].forEach(e=>e.dispose()))}checkInputShapeAndType(t){Object.keys(t).forEach(e=>{let o=t[e],[n]=le(e),s=this.graph.nodes[n];if(s.attrParams.shape&&s.attrParams.shape.value){let a=s.attrParams.shape.value,i=a.length===o.shape.length&&o.shape.every((p,c)=>a[c]===-1||a[c]===p);w.assert(i,()=>"The shape of dict['".concat(s.name,"'] provided in ")+"model.execute(dict) must be [".concat(a,"], but was ")+"[".concat(o.shape,"]"))}s.attrParams.dtype&&s.attrParams.dtype.value&&w.assert(o.dtype===s.attrParams.dtype.value,()=>"The dtype of dict['".concat(s.name,"'] provided in ")+"model.execute(dict) must be "+"".concat(s.attrParams.dtype.value,", but was ").concat(o.dtype))})}mapInputs(t){var e,o;let n={};for(let s in t){let a=(o=(e=this._signature)===null||e===void 0?void 0:e.inputs)===null||o===void 0?void 0:o[s];a!=null?n[a.name]=t[s]:n[s]=t[s]}return n}checkInputs(t){let e=Object.keys(t).filter(o=>{let[n]=le(o);return this.graph.nodes[n]==null});if(e.length>0)throw new Error("The dict provided in model.execute(dict) has "+"keys: [".concat(e,"] that are not part of graph"))}mapOutputs(t){return t.map(e=>{var o,n;let s=(n=(o=this._signature)===null||o===void 0?void 0:o.outputs)===null||n===void 0?void 0:n[e];return s!=null?s.name:e},{})}checkOutputs(t){t.forEach(e=>{let[o]=le(e);if(!this.graph.nodes[o])throw new Error("The output '".concat(e,"' is not found in the graph"))})}};var rc=class{constructor(t={},e={}){this.hashTableNameToHandle=t,this.hashTableMap=e}addHashTable(t,e){this.hashTableNameToHandle[t]=e.handle,this.hashTableMap[e.id]=e}getHashTableHandleByName(t){return this.hashTableNameToHandle[t]}getHashTableById(t){return this.hashTableMap[t]}dispose(){for(let t in this.hashTableMap)this.hashTableMap[t].clearAndClose(),delete this.hashTableMap[t];for(let t in this.hashTableNameToHandle)this.hashTableNameToHandle[t].dispose(),delete this.hashTableNameToHandle[t]}};/**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */var NC="?tfjs-format=file",wC="model.json",oc=class{get modelVersion(){return this.version}get inputNodes(){return this.executor.inputNodes}get outputNodes(){return this.executor.outputNodes}get inputs(){return this.executor.inputs}get outputs(){return this.executor.outputs}get weights(){return this.executor.weightMap}get metadata(){return this.artifacts.userDefinedMetadata}get modelSignature(){return this.signature}get modelStructuredOutputKeys(){return this.structuredOutputKeys}constructor(t,e={},o=Ts){this.modelUrl=t,this.loadOptions=e,this.version="n/a",this.io=o,e==null&&(this.loadOptions={}),this.resourceManager=new rc}findIOHandler(){let t=this.modelUrl;if(t.load!=null)this.handler=t;else if(this.loadOptions.requestInit!=null)this.handler=this.io.browserHTTPRequest(t,this.loadOptions);else{let e=this.io.getLoadHandlers(t,this.loadOptions);if(e.length===0)e.push(this.io.browserHTTPRequest(t,this.loadOptions));else if(e.length>1)throw new Error("Found more than one (".concat(e.length,") load handlers for ")+"URL '".concat([t],"'"));this.handler=e[0]}}load(){if(this.findIOHandler(),this.handler.load==null)throw new Error("Cannot proceed with model loading because the IOHandler provided does not have the `load` method implemented.");let t=this.handler.load();return w.isPromise(t)?t.then(e=>e.getWeightStream==null?this.loadSync(e):this.loadStreaming(e)):this.loadSync(t)}loadSync(t){let e=this.io.decodeWeights(t.weightData,t.weightSpecs);return this.loadWithWeightMap(t,e)}async loadStreaming(t){if(t.getWeightStream==null)throw new Error("Model artifacts missing streamWeights function");let e=await Ei(t.getWeightStream(),t.weightSpecs);return this.loadWithWeightMap(t,e)}loadWithWeightMap(t,e){this.artifacts=t;let o=this.artifacts.modelTopology,n=this.artifacts.signature;if(this.artifacts.userDefinedMetadata!=null){let s=this.artifacts.userDefinedMetadata;s.signature!=null&&(n=s.signature),s.structuredOutputKeys!=null&&(this.structuredOutputKeys=s.structuredOutputKeys)}if(this.signature=n,this.version="".concat(o.versions.producer,".").concat(o.versions.minConsumer),this.executor=new Os(Fs.Instance.transformGraph(o,this.signature)),this.executor.weightMap=this.convertTensorMapToTensorsMap(e),this.executor.resourceManager=this.resourceManager,t.modelInitializer!=null&&t.modelInitializer.node!=null){let s=Fs.Instance.transformGraph(t.modelInitializer);this.initializer=new Os(s),this.initializer.weightMap=this.executor.weightMap,this.initializer.resourceManager=this.resourceManager,this.initializerSignature=t.initializerSignature}return!0}async save(t,e){if(typeof t=="string"){let o=this.io.getSaveHandlers(t);if(o.length===0)throw new Error("Cannot find any save handlers for URL '".concat(t,"'"));if(o.length>1)throw new Error("Found more than one (".concat(o.length,") save handlers for ")+"URL '".concat(t,"'"));t=o[0]}if(t.save==null)throw new Error("GraphModel.save() cannot proceed because the IOHandler provided does not have the `save` attribute defined.");return t.save(this.artifacts)}addStructuredOutputNames(t){if(this.structuredOutputKeys){let e=t instanceof Bt?[t]:t,o={};return e.forEach((n,s)=>o[this.structuredOutputKeys[s]]=n),o}return t}predict(t,e){let o=this.execute(t,this.outputNodes);return this.addStructuredOutputNames(o)}async predictAsync(t,e){let o=await this.executeAsync(t,this.outputNodes);return this.addStructuredOutputNames(o)}normalizeInputs(t){var e;if(!(t instanceof Bt)&&!Array.isArray(t)){let s=(e=this.signature)===null||e===void 0?void 0:e.inputs;if(s!=null)for(let a in s){let i=s[a];i.resourceId!=null&&(t[a]=this.resourceIdToCapturedInput[i.resourceId])}return t}t=Array.isArray(t)?t:[t];let o=Object.keys(this.resourceIdToCapturedInput).length;if(t.length+o!==this.inputNodes.length)throw new Error("Input tensor count mismatch, the graph model has ".concat(this.inputNodes.length-o," non-resource placeholders, while there are ").concat(t.length," input tensors provided."));let n=0;return this.inputNodes.reduce((s,a)=>{var i,p,c;let l=(c=(p=(i=this.signature)===null||i===void 0?void 0:i.inputs)===null||p===void 0?void 0:p[a])===null||c===void 0?void 0:c.resourceId;return l!=null?s[a]=this.resourceIdToCapturedInput[l]:s[a]=t[n++],s},{})}normalizeOutputs(t){return t=t||this.outputNodes,Array.isArray(t)?t:[t]}executeInitializerGraph(){return this.initializer==null?[]:this.initializerSignature==null?this.initializer.execute({},[]):this.initializer.execute({},Object.keys(this.initializerSignature.outputs))}async executeInitializerGraphAsync(){return this.initializer==null?[]:this.initializerSignature==null?this.initializer.executeAsync({},[]):this.initializer.executeAsync({},Object.keys(this.initializerSignature.outputs))}setResourceIdToCapturedInput(t){if(this.resourceIdToCapturedInput={},this.initializerSignature){let e=this.initializerSignature.outputs,o=Object.keys(e);for(let n=0;n<o.length;n++){let s=o[n],a=e[s];this.resourceIdToCapturedInput[a.resourceId]=t[n]}}}execute(t,e){this.resourceIdToCapturedInput==null&&this.setResourceIdToCapturedInput(this.executeInitializerGraph()),t=this.normalizeInputs(t),e=this.normalizeOutputs(e);let o=this.executor.execute(t,e);return o.length>1?o:o[0]}async executeAsync(t,e){this.resourceIdToCapturedInput==null&&this.setResourceIdToCapturedInput(await this.executeInitializerGraphAsync()),t=this.normalizeInputs(t),e=this.normalizeOutputs(e);let o=await this.executor.executeAsync(t,e);return o.length>1?o:o[0]}getIntermediateTensors(){return this.executor.getIntermediateTensors()}disposeIntermediateTensors(){this.executor.disposeIntermediateTensors()}convertTensorMapToTensorsMap(t){return Object.keys(t).reduce((e,o)=>(e[o]=[t[o]],e),{})}dispose(){this.executor.dispose(),this.initializer&&(this.initializer.dispose(),this.resourceIdToCapturedInput&&zt(this.resourceIdToCapturedInput)),this.resourceManager.dispose()}};async function gu(r,t={},e=Ts){if(r==null)throw new Error("modelUrl in loadGraphModel() cannot be null. Please provide a url or an IOHandler that loads the model");t==null&&(t={}),t.fromTFHub&&typeof r=="string"&&(r=TC(r));let o=new oc(r,t,e);return await o.load(),o}function TC(r){return r.endsWith("/")||(r=r+"/"),"".concat(r).concat(wC).concat(NC)}/** @license See the LICENSE file. *//**
 * @license
 * Copyright 2018 Google LLC. All Rights Reserved.
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 * =============================================================================
 */async function SC({rgba:r,sleeves:t}){await lm("cpu");let e=await gu(new URL("movenet-v4.json",self.location.href).href),o=new Int32Array(36864*3);for(let u=0,m=0;u<r.length;u+=4)o[m++]=r[u],o[m++]=r[u+1],o[m++]=r[u+2];let n=fp(o,[1,192,192,3],"int32"),a=await e.execute(n).data();function i(u){let[m,f,h]=a.slice(u*3,u*3+3);return{id:u,x:(f*192-24)/144,y:m,score:h}}let p=[5,6].map(i).sort((u,m)=>u.x-m.x),[c,l]=p;return!p.every(u=>u.score>=.45&&u.x>.04&&u.x<.96&&u.y>.05&&u.y<.92)||l.x-c.x<.13||Math.abs(c.y-l.y)>.45*(l.x-c.x)?null:p.map((u,m)=>{let f=p[1-m],h={x:u.x+.08*(u.x-f.x),y:u.y+.08*(u.y-f.y)};if(t){let x=i(u.id+2),d=i(u.id+4),b=k=>k.score>=.45&&k.x>0&&k.x<1&&k.y>0&&k.y<1;if(b(x)){let k=(I,v)=>({x:(v.x-I.x)*144,y:(v.y-I.y)*192});h.upper=k(u,x),b(d)&&(h.lower=k(x,d))}}return h})}self.onmessage=async({data:r})=>{try{self.postMessage({points:await SC(r instanceof Uint8ClampedArray?{rgba:r}:r)})}catch{self.postMessage({error:!0})}};})();
