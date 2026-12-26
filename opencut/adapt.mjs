import {readFileSync,writeFileSync} from 'node:fs';
function patch(path,fn){
 const before=readFileSync('src/'+path,'utf8').replaceAll('\r','');
 const after=fn(before);
 if(before===after)throw Error(path);
 writeFileSync('src/'+path,after);
}
patch('app/editor/[project_id]/page.tsx',s=>s.replace(/^import (?:\{ (?:Onboarding|MobileGate|ChangelogNotification) \} ).*$/gm,'').replace(/<\/?(?:MobileGate|Onboarding|ChangelogNotification|DegradedRendererBanner)\s*\/?\s*>/g,'').replace('h-screen w-screen','h-dvh w-screen').replace('const { panels',`
 const [phone,setPhone]=useState(innerWidth<980);
 const [pane,setPane]=useState(1);
 useEffect(()=>{
   const update=()=>setPhone(innerWidth<980);
   window.addEventListener("resize",update);
   window.addEventListener("message",receive);
   parent.postMessage({type:"oc-ready"},location.origin);
   function receive(e){
    if(e.origin!==location.origin||e.source!==parent||e.data?.type!=="oc-file"||!(e.data.file instanceof File))return;
    const dt=new DataTransfer();dt.items.add(e.data.file);
    document.activeElement?.blur();
    window.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true,cancelable:true}));
   }
   return ()=>{window.removeEventListener("resize",update);window.removeEventListener("message",receive)};
 },[]);
 const { panels`).replace('import { useMemo','import { useEffect,useMemo').replace('return (\n\t\t<ResizablePanelGroup',`
 if(phone)return <div className="phone-cut">
  <nav>{["Медіа","Перегляд","Властивості"].map((name,i)=><button key={i} aria-pressed={pane===i} onClick={()=>setPane(i)}>{name}</button>)}</nav>
  <div className="workspace">{pane===0?<AssetsPanel/>:pane===1?<PreviewPanel overlayControls={overlayControls} overlayInstances={overlaySource.instances} onOverlayVisibilityChange={setOverlayVisibility}/>:<PropertiesPanel/>}</div>
  <div className="sequence"><Timeline/></div>
 </div>;
 return (
  <ResizablePanelGroup`));
patch('components/editor/editor-header.tsx',s=>s.replace(/^import .*FeedbackPopover.*$/m,'').replace('<FeedbackPopover />','').replace('<ThemeToggle />','').replace('<EditableProjectName />','<button className="back-orysa" onClick={()=>parent.postMessage({type:"oc-close"},location.origin)}>‹ Orysa</button><EditableProjectName />'));
patch('components/editor/export-button.tsx',s=>s.replace('downloadBuffer({',`if(window.parent!==window && result.buffer.byteLength<=25*1024*1024){
    parent.postMessage({type:"oc-export",file:new File([result.buffer],"OpenCut."+format,{type:getExportMimeType({format})})},location.origin);
   }else downloadBuffer({`).replaceAll('>Export</span>','>Експорт</span>').replace(/\n\s+Export\n/,'\n До Orysa · до 25 МБ\n'));
for(const f of ['fonts/google-fonts.ts','services/renderer/effect-preview.ts'])patch(f,s=>s.replaceAll('"/fonts/','"/opencut/fonts/').replaceAll('"/effects/','"/opencut/effects/'));
patch('components/editor/panels/assets/tabbar.tsx',s=>s.replace('TAB_KEYS.map','TAB_KEYS.filter(key=>key!=="transitions"&&key!=="adjustment").map'));
patch('components/editor/panels/assets/assets-panel-store.tsx',s=>s.replace('label: "Media"','label: "Медіа"').replace('label: "Sounds"','label: "Звук"').replace('label: "Text"','label: "Текст"').replace('label: "Stickers"','label: "Стікери"').replace('label: "Effects"','label: "Ефекти"').replace('label: "Captions"','label: "Субтитри"').replace('label: "Settings"','label: "Опції"'));
patch('components/editor/panels/assets/views/assets.tsx',s=>s.replace('title="Assets"','title="Медіатека"').replace(/\n\s+Import\n/,'\n Імпорт\n'));
patch('components/editor/panels/assets/draggable-item.tsx',s=>s.replace('opacity-0 group-hover:opacity-100','oc-plus opacity-0 group-hover:opacity-100'));
patch('stickers/providers/flags.ts',s=>s.replace('"/flags"','"/opencut/flags"'));
patch('components/editor/export-button.tsx',s=>s.replace('}else downloadBuffer({','}else {if(window.parent!==window)parent.postMessage({type:"oc-large"},location.origin);downloadBuffer({').replace('editor.project.clearExportState();\n\t\t\tonOpenChange(false);','}\n   editor.project.clearExportState();\n\t\t\tonOpenChange(false);').replace('Export project','Експорт відео').replace('Exporting project','Обробка відео').replace('>Format<','>Формат<').replace('>Quality<','>Якість<').replace('>Audio<','>Аудіо<').replace('Include audio in export','Зберегти звук').replace('Low - Smallest file size','Низька · менший файл').replace('Medium - Balanced','Середня').replace('High - Recommended','Висока · рекомендовано').replace('Very high - Largest file size','Найвища · більший файл'));
patch('app/editor/[project_id]/page.tsx',s=>s.replace('type:"oc-ready"','type:"oc-ready",id:window.projectId'));
patch('sounds/components/assets-view.tsx',s=>s.replace('export function SoundsView() {',`export function SoundsView(){
 return <div className="p-4 text-sm"><p>Додайте свій аудіофайл до проєкту. Звук можна обрізати й переміщати на окремій доріжці.</p><input aria-label="Додати звук" type="file" accept="audio/*" className="mt-4 max-w-full" onChange={e=>{
  const f=e.target.files?.[0];if(!f)return;
  const dt=new DataTransfer();dt.items.add(f);e.target.blur();
  window.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true,cancelable:true}));
 }}/></div>
}
function RemoteSoundsView() {`));
