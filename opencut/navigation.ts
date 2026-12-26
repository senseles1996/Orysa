export const exit=()=>parent.postMessage({type:'oc-close'},location.origin)
const router={push:exit,replace:exit};
export const useRouter=()=>router;
export const useParams=()=>({project_id:window.projectId});
