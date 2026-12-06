/* Shared overlay transport: SSE first, bounded polling when no events arrive. */
function rltLive(receive){
 let last=0, stream=null, pending=false, closed=false, retryAt=0;
 function deliver(d){last=Date.now();receive(d)}
 function connect(){if(closed||typeof EventSource==='undefined')return;try{stream=new EventSource('/events');stream.onmessage=e=>{try{deliver(JSON.parse(e.data))}catch(err){console.error(err)}};stream.onerror=()=>{last=0}}catch(err){console.error(err)}}
 async function poll(){if(closed||pending||Date.now()<retryAt||Date.now()-last<1800)return;pending=true;let controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),2000);try{let r=await fetch('/api/live',{cache:'no-store',signal:controller.signal});if(r.ok){let d=await r.json();if(Date.now()-last>=1800)receive(d)}else retryAt=Date.now()+1000}catch(err){retryAt=Date.now()+1000}finally{clearTimeout(timeout);pending=false}}
 connect();poll();let timer=setInterval(poll,150);let reconnect=setInterval(()=>{if(Date.now()-last>5000){if(stream)stream.close();connect()}},5000);
 window.addEventListener('pagehide',()=>{closed=true;clearInterval(timer);clearInterval(reconnect);if(stream)stream.close()},{once:true});
}
