import http from 'node:http';
import {readFile} from 'node:fs/promises';
const files = {'/app.js':'text/javascript','/style.css':'text/css','/index.html':'text/html'};
http.createServer(async(req,res)=>{
  try {
    if(req.url.startsWith('/api/')){
      const upstream=http.request({hostname:'127.0.0.1',port:process.env.API_PORT||8000,path:req.url.slice(4),method:req.method,headers:req.headers},r=>{res.writeHead(r.statusCode,r.headers);r.pipe(res)});
      upstream.on('error',()=>{res.writeHead(502);res.end('API unavailable')});
      req.pipe(upstream);return;
    }
    const file=Object.hasOwn(files,req.url)?req.url:'/index.html';
    res.setHeader('Content-Type',files[file]);res.end(await readFile(new URL('.'+file,import.meta.url)));
  } catch {res.writeHead(500);res.end()}
}).listen(Number(process.env.PORT||5173),'127.0.0.1');
