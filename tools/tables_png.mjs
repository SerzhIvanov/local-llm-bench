// Перерисовать картинки таблиц: python3 tools/tables_png.py вызывает этот файл
import fs from 'node:fs'; import path from 'node:path'; import {browser} from '../suites/big/cdp.mjs';
const [,,dir,out]=process.argv,b=await browser(dir);
for(const f of fs.readdirSync(dir).filter(x=>x.endsWith('.html')).sort()){await b.size(1600,100); await b.go('/'+f,60); const [w,h]=await b.eval(`[Math.ceil(Math.max(...[...document.querySelectorAll('table')].map(t=>t.getBoundingClientRect().right))+24),Math.ceil(document.documentElement.scrollHeight)]`); await b.size(w,h); await b.shot(path.join(out,f.replace('.html','.png'))); console.log(f,w,h)}
await b.close();
