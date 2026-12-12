'use strict';
(()=>{const button=document.getElementById('install'),help=document.getElementById('installHelp'),status=document.getElementById('installStatus');let prompt=null;
 const standalone=()=>matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
 function installed(){button.hidden=true;help.hidden=true;status.textContent='ホーム画面からご利用いただけます。'}
 if(standalone())installed();
 window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();prompt=e;if(!standalone())button.hidden=false});
 button.onclick=async()=>{if(!prompt)return;const current=prompt;prompt=null;button.hidden=true;try{await current.prompt();const result=await current.userChoice;if(result.outcome==='accepted')status.textContent='追加を受け付けました。';else help.open=true}catch{help.open=true}};
 window.addEventListener('appinstalled',installed);
 if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{});
})();