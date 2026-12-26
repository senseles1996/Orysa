import wasm from 'vite-plugin-wasm';
import {resolve} from 'node:path';
export default {
 base:'/opencut/',plugins:[wasm()],worker:{format:'es',plugins:()=>[wasm()]},
 resolve:{alias:{'@':resolve('src'),'next/navigation':resolve('navigation.ts'),'next/image':resolve('image.tsx'),'next/link':resolve('link.tsx')}},
 define:{'process.env.NODE_ENV':'"production"'},
 build:{target:'esnext',sourcemap:false,assetsInlineLimit:0}
};
