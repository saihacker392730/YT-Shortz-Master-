// Trusted-render guard: fail before any Node outbound connection to a remote host.
import net from 'node:net';
import {syncBuiltinESMExports} from 'node:module';
const allowed=new Set(['localhost','127.0.0.1','::1','[::1]']);
const original=net.Socket.prototype.connect;
net.Socket.prototype.connect=function(...args){
 const normalized=Array.isArray(args[0])?args[0]:args;
 const first=normalized[0];let host;
 if(first&&typeof first==='object'){
  if(first.path){if(!String(first.path).startsWith('\\\\.\\pipe\\'))throw new Error('Only local browser pipes allowed');return original.apply(this,args)}
  host=first.host||first.hostname||'localhost';
 }else if(typeof first==='number'){host=typeof normalized[1]==='string'?normalized[1]:'localhost'}
 else throw new Error('Unexpected transport refused');
 if(!allowed.has(String(host).toLowerCase()))throw new Error('Remote setup transfer blocked: use CreatorForge budget manager');
 return original.apply(this,args);
};
const nativeFetch=globalThis.fetch;
globalThis.fetch=(input,init)=>{
 const target=new URL(typeof input==='string'||input instanceof URL?input:input.url);
 if(!allowed.has(target.hostname.toLowerCase()))return Promise.reject(new Error('Remote fetch blocked by CreatorForge setup policy'));
 return nativeFetch(input,init);
};
syncBuiltinESMExports();
