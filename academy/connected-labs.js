'use strict';
(()=>{
 const el=id=>document.getElementById(id);
 const routes={robomir:{title:'Робомир · панорамные кабинеты 360°',url:'robomir/index.html'},infosfera:{title:'ИНФОСФЕРА 360° · пять кабинетов информатики',url:'infosfera/index.html'},history:{title:'История вычислительной техники · 360°',url:'https://computer-history-360-museum.bloomyknoll10.chatgpt.site/'},robotics:{title:'Академия робототехники · 360°',url:'https://robo-360-academy.bloomyknoll10.chatgpt.site/'}};
 const tour=el('connectedTourFrame'),hands=el('handsFrame');
 function closeTour(){try{tour.contentWindow?.speechSynthesis?.cancel()}catch{}tour.src='about:blank';el('connectedTourPanel').hidden=true;}
 function stopHands(){try{hands.contentWindow?.speechSynthesis?.cancel()}catch{}hands.src='about:blank';hands.hidden=true;el('handsState').textContent='Лаборатория закрыта. Камера выключена. Нажми «Открыть лабораторию», чтобы начать снова.';}
 async function full(frame){if(frame.hidden||!frame.getAttribute('src')||frame.getAttribute('src')==='about:blank')return;try{await frame.requestFullscreen()}catch{el('toast').textContent='Полноэкранный режим недоступен в этом браузере.';el('toast').style.display='block';setTimeout(()=>el('toast').style.display='none',3000)}}
 function openTour(id,scroll=true){const route=routes[id];if(!route)return;try{tour.contentWindow?.speechSynthesis?.cancel()}catch{}el('connectedTourTitle').textContent=route.title;el('connectedTourDirect').href=route.url;el('connectedTourPanel').hidden=false;if(tour.getAttribute('src')!==route.url)tour.src=route.url;if(scroll)el('connectedTourPanel').scrollIntoView({behavior:'smooth',block:'start'});}
 window.navigatorOpenTour=openTour;
 document.querySelectorAll('[data-connected-tour]').forEach(b=>b.addEventListener('click',()=>openTour(b.dataset.connectedTour)));
 el('connectedTourClose').onclick=closeTour;el('connectedTourFull').onclick=()=>full(tour);
 el('handsLaunch').onclick=()=>{if(location.protocol==='file:'){el('handsState').textContent='Сначала распакуй весь архив и запусти START_WINDOWS.bat: модули и камера требуют localhost или HTTPS.';return}if(hands.getAttribute('src')!=='stem-3d/index.html')hands.src='stem-3d/index.html';hands.hidden=false;el('handsState').textContent='В лаборатории нажми «Включить камеру» и разреши доступ. При выходе из раздела камера выключается.';};
 el('handsFull').onclick=()=>full(hands);el('handsStop').onclick=stopHands;
 window.navigatorConnectedLeave=page=>{if(page==='hands')stopHands();if(page==='tours')closeTour()};
 if(!el('tours').hidden)openTour('robomir',false);
 window.addEventListener('pagehide',()=>{stopHands();closeTour()});
})();
