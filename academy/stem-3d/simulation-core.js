/* Educational discrete control logic, not an electrical/SPICE solver. */
window.STEM_SIM={required:[['5V','VCC'],['GND','GND module'],['OUT','A0'],['D8','IN driver'],['LOAD +','MOTOR +'],['MOTOR −','LOAD −']],evaluate(project,s,connected){const power=!!s.power&&connected,fire=!!s.flame,near=+s.distance<20,hot=+s.temperature>28,dark=+s.light<35,wet=+s.water>15;const o={powered:power,led:false,alarm:false,pump:false,fan:false,motor:false,servo:0,reason:'Сначала соедините цепь и включите питание. / Алдымен тізбекті қосып, қоректі қосыңыз.'};if(!power)return o;o.reason='Алгоритм выполняется. / Алгоритм орындалуда.';o.alarm=fire||!!s.fall||+s.gas>60;
if(project==='house'){o.led=dark;o.fan=hot&&!fire;o.servo=near&&!fire?90:0}
if(project==='greenhouse'){o.pump=+s.soil<35&&wet&&!fire;o.fan=hot&&!fire;o.led=dark;o.servo=hot?65:0}
if(project==='school'){o.led=dark&&!!s.motion;o.fan=hot&&!fire;o.servo=near&&!o.alarm?90:0}
if(project==='farm'){o.pump=+s.level<35&&wet&&!fire;o.fan=hot&&!fire;o.motor=!!s.touch&&!fire;o.led=dark}
if(project==='bridge'){o.servo=!!s.touch&&!near&&!fire?80:0;o.led=o.servo>0||near;o.motor=o.servo>0}
if(project==='firebot'){o.motor=!fire&&!near;o.pump=fire&&wet;o.servo=fire?70:0;o.led=fire||near}
if(project==='artist'){o.motor=!!s.touch&&!near&&!o.alarm;o.servo=o.motor?55:0;o.led=o.motor}
if(!['house','greenhouse','school','farm','bridge','firebot','artist'].includes(project)){o.led=dark||fire||near||!!s.touch||!!s.motion||o.alarm;o.pump=!!s.touch&&wet&&!fire;o.fan=hot&&!fire;o.motor=!!s.touch&&!near&&!fire;o.servo=near?90:0}
if(o.alarm&&project!=='firebot'){o.motor=false;o.pump=false;o.servo=0;o.reason='Тревога: обычные приводы остановлены. / Дабыл: қалыпты жетектер тоқтады.'}else if((project==='greenhouse'&&+s.soil<35||project==='firebot'&&fire||project==='farm'&&+s.level<35)&&!wet)o.reason='Насос заблокирован: нет воды в баке. / Сорғы бұғатталған: бакта су жоқ.';
return o;}};
