"""Contextual returns and responsive home links without a browser dependency."""
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class NavigationReturnTests(unittest.TestCase):
    def test_contextual_return_and_responsive_wordmark(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import vm from 'node:vm';
            const source=fs.readFileSync('static/clear-nav.js','utf8');
            const origin='https://orysa.example';
            function view({path='/live',ref='',backPath='/',dock=false,historyUrl,
                           hasNavigation=false,creator=false,watch=false}={}) {
              const listeners={}, docListeners={}, attrs=new Map([['href','/']]);
              const makeLink = (href, visible=true) => ({
                get href(){return new URL(href,origin).href},
                set href(value){href=value},
                get pathname(){return new URL(href,origin).pathname},
                get search(){return new URL(href,origin).search},
                get hash(){return new URL(href,origin).hash},
                hasAttribute:()=>false, matches:()=>watch,
                getClientRects:()=>visible?[{}]:[],
                addEventListener:(type,fn)=>listeners[type]=fn,
                classList:{contains:()=>creator,toggle:(name,value)=>{if(name==="dock-redundant")parentHidden=value;}}
              });
              let dockShown=dock, visits=0, assigned=null;
              const home={getClientRects:()=>dockShown?[{}]:[]};
              const logo={setAttribute:(k,v)=>attrs.set(k,v),removeAttribute:k=>attrs.delete(k)};
              const back=makeLink(backPath);
              let archiveHidden=false, parentHidden=false;
              const archive=makeLink('/messages');
              archive.classList.toggle=(name,value)=>{if(name==='dock-redundant') archiveHidden=value;};
              const dockChat=makeLink('/messages');
              dockChat.getClientRects=()=>dockShown?[{}]:[];
              const main={querySelectorAll:()=>[],classList:{add(){}},querySelector:s=>s.startsWith('.saved-index')?archive:null};
              const document={
                referrer:ref,visibilityState:'visible',documentElement:{lang:'uk'},
                querySelectorAll:s=>s==='nav.bottom-nav a[href]'?[dockChat]:[],
                querySelector(s){
                  if(s==='main.container') return main;
                  if(s==='a.section-back')return back;
                  if(s.includes('header.topbar .logo'))return logo;
                  if(s.includes('body > .bottom-nav'))return home;
                  return null;
                },
                addEventListener:(type,fn)=>docListeners[type]=fn
              };
              const window={addEventListener:(type,fn)=>{
                const prior=listeners[type];listeners[type]=prior?()=>{prior();fn()}:fn;
              }};
              if(hasNavigation)window.navigation={
                canGoBack:!!historyUrl,currentEntry:{index:1},
                entries:()=>[{url:historyUrl}],
                back:()=>{visits++;return {finished:Promise.resolve()}}
              };
              vm.runInNewContext(source,{
                document,window,URL,location:{origin,pathname:path,assign:v=>assigned=v},
                getComputedStyle:()=>({visibility:'visible'}),history:{}
              });
              function click(link=back,extra={},delegated=false){
                const event={button:0,defaultPrevented:false,target:{closest:()=>link},
                  preventDefault(){this.defaultPrevented=true},...extra};
                (delegated?docListeners.click:listeners.click)(event);
                return event.defaultPrevented;
              }
              return {click,back,makeLink,attrs,resize(show){dockShown=show;listeners.resize()},
                get visits(){return visits},get assigned(){return assigned},get parentHidden(){return parentHidden},get archiveHidden(){return archiveHidden}};
            }
            // Without Navigation API, use the safe exact list URL rather than
            // guessing that the referrer is the immediately preceding entry.
            let v=view({path:'/shop',backPath:'/search',ref:origin+'/search?q=coat&tab=people'});
            assert.equal(v.click(),false);
            assert.equal(v.back.href,origin+'/search?q=coat&tab=people');
            for(const ref of ['https://evil.example/search?q=coat',origin+'/settings','invalid','']){
              v=view({path:'/shop',backPath:'/search',ref});
              assert.equal(v.click(),false);assert.equal(v.back.href,origin+'/search');
            }
            v=view({path:'/looks',backPath:'/me?tab=wardrobe',ref:origin+'/me?tab=posts'});
            assert.equal(v.click(),false);assert.equal(v.back.href,origin+'/me?tab=wardrobe');
            v=view({path:'/shop',backPath:'/search',ref:origin+'/search?q=coat'});
            v.click(v.back,{metaKey:true});assert.equal(v.back.href,origin+'/search');
            v=view({path:'/shop',backPath:'/search',hasNavigation:true,historyUrl:origin+'/search?q=coat'});
            assert.equal(v.click(),true);assert.equal(v.visits,1);
            v=view({path:'/shop',backPath:'/search',hasNavigation:true,ref:origin+'/search?q=coat'});
            assert.equal(v.click(),false);assert.equal(v.back.href,origin+'/search');
            v=view({path:'/watch',backPath:'/search',watch:true,ref:origin+'/?feed=news&page=2'});
            let link=v.makeLink('/?feed=all');
            assert.equal(v.click(link,{},true),false);
            assert.equal(link.href,origin+'/?feed=news&page=2');
            v=view({path:'/watch',backPath:'/search',watch:true,ref:origin+'/?feed=all&unexpected=1'});
            link=v.makeLink('/?feed=all');v.click(link,{},true);
            assert.equal(link.href,origin+'/?feed=all');
            // Phone -> desktop -> phone restores and suppresses Home as needed.
            v=view({path:'/shop',backPath:'/search',dock:true});
            assert.equal(v.attrs.has('href'),false);
            v.resize(false);assert.equal(v.attrs.get('href'),'/');assert.equal(v.attrs.has('role'),false);
            v.resize(true);assert.equal(v.attrs.has('href'),false);
            v=view({path:'/groups',backPath:'/messages',dock:true});
            assert.equal(v.parentHidden,true);
            v.resize(false);assert.equal(v.parentHidden,false);
            v=view({path:'/groups',backPath:'/messages',dock:true,ref:origin+'/messages?q=abc'});
            assert.equal(v.parentHidden,false);
            // The archive only needs its separate Back link for a real inbox return, or without the dock.
            v=view({path:'/messages/saved/all',dock:true,ref:origin+'/profile/me'});
            assert.equal(v.archiveHidden,true);
            v.resize(false);assert.equal(v.archiveHidden,false);
            v.resize(true);assert.equal(v.archiveHidden,true);
            v=view({path:'/messages/saved/all',dock:true,ref:origin+'/messages?q=test'});
            assert.equal(v.archiveHidden,false);
            v=view({path:'/messages/saved/all',dock:true,hasNavigation:true,historyUrl:origin+'/messages'});
            assert.equal(v.archiveHidden,false);
        """], check=True)
