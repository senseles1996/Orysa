import './src/app/globals.css';
import './mobile.css';
import {createRoot} from 'react-dom/client';
import {ThemeProvider} from 'next-themes';
import {TooltipProvider} from '@/components/ui/tooltip';
import {Toaster} from 'sonner';
import {EditorCore} from '@/core';
import Editor from './src/app/editor/[project_id]/page';
const root=document.getElementById("root");
async function boot(){
 const editor=EditorCore.getInstance();
 const id=location.hash.slice(1);
 window.projectId=/^[a-zA-Z0-9_-]{6,80}$/.test(id)?id:await editor.project.createNewProject({name:"Мій монтаж"});
 createRoot(root).render(<ThemeProvider attribute="class" forcedTheme="dark"><TooltipProvider><Toaster/><Editor/></TooltipProvider></ThemeProvider>);
}
boot().catch(e=>{console.error(e);root.textContent="Не вдалося відкрити OpenCut. Перевірте доступ до сховища браузера."});
