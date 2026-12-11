(()=>{'use strict';
// Only the site's own speech: this file is never included in D-ID documents.
const key='navigator-accessibility-v2',revision='navigator-soft-voice-v3';
function read(){try{return JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{return {}}}
try{if(localStorage.getItem(revision)!=='1'){const s=read();localStorage.setItem(key,JSON.stringify({...s,lang:s.lang||'ru',rate:.84,pitch:1,voices:{}}));localStorage.setItem(revision,'1')}}catch{}
const male=/\b(pavel|dmitry|dmitri|maxim|filipp|alexander|male|andrey|danil|mikhail|erm ek|daulet)\b|павел|дмитри|максим|филипп|мужск|ерке?к/i;
const female=/sau[lł]e|aigul|svetlana|irina|dariya|aliya|female|alena|alyona|elena|milena|daria|jane|светлана|ирина|ал[её]на|дарья|әйел|женск/i;
function score(v){return (female.test(v.name)?150:0)+(/natural|neural|online/i.test(v.name)?35:0)+(v.default?2:0)-(male.test(v.name)&&!female.test(v.name)?300:0)}
function selectVoice(list,lang,selected){const matching=list.filter(v=>v.lang.toLowerCase().startsWith(lang));return matching.find(v=>v.voiceURI===selected)||matching.sort((a,b)=>score(b)-score(a))[0]||null}
const synth=window.speechSynthesis;
if(synth){const original=synth.speak.bind(synth);synth.speak=function(utterance){const settings=read();let lang=(utterance.lang||'').toLowerCase();if(lang.startsWith('ru'))lang='ru';else if(lang.startsWith('kk')||lang.startsWith('kz'))lang='kk';else lang=settings.lang==='kk'?'kk':'ru';const voice=selectVoice(synth.getVoices(),lang,settings.voices?.[lang]);if(voice){utterance.voice=voice;utterance.lang=voice.lang}else utterance.lang=lang==='kk'?'kk-KZ':'ru-RU';utterance.rate=Math.min(1,Math.max(.65,Number(settings.rate)||.84));utterance.pitch=1;utterance.volume=1;return original(utterance)}}
})();
