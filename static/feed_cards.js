// Card init (photo fallback + inline map quiz). Safe to re-run on
// cards appended by infinite scroll; each article is bound once.
window.__gbInitCards = root => {
root.querySelectorAll('article:not(.recall-card):not([data-gb-bound])').forEach(article=>{article.dataset.gbBound='1';
const image=article.querySelector('img'),status=article.querySelector('.status');
function fallback(){article.classList.remove('has-photo');if(image)image.hidden=true;status.textContent=article.dataset.visualLabel;article.dispatchEvent(new Event('photo-unavailable'))}
function loaded() {
  if (image.naturalWidth < 100 || image.naturalHeight < 60) {
    fallback();
    return;
  }
  article.classList.add('has-photo');
  if (image.naturalWidth >= image.naturalHeight) {
    article.classList.add('wide-photo');
    article.style.setProperty('--wide-photo', 'url(' + CSS.escape(image.currentSrc || image.src) + ')');
  }
  status.textContent = '写真出典：' + article.querySelector('.credit a').textContent;
  article.dispatchEvent(new Event('photo-ready'));
}

if(image){image.addEventListener('load',loaded);image.addEventListener('error',fallback);if(image.complete){if(image.naturalWidth)loaded();else fallback()}}else fallback();
});


root.querySelectorAll('.inline-quiz[data-config]:not([data-gb-bound])').forEach(quiz=>{quiz.dataset.gbBound='1';
 const article=quiz.closest('article'),title=article.querySelector('.headline-text'),originalTitle=title.textContent;
 const config=JSON.parse(quiz.dataset.config);
 const nameMode=Math.random()<.5;quiz.dataset.mode=nameMode?'name':'location';article.classList.add('quiz-pending');
 article.addEventListener('photo-ready',()=>{quiz.hidden=true;article.classList.remove('quiz-pending','quiz-done');title.textContent=originalTitle});
 if(article.classList.contains('has-photo')){quiz.hidden=true;article.classList.remove('quiz-pending');title.textContent=originalTitle;return}
 article.addEventListener('photo-unavailable',()=>{quiz.hidden=false;article.classList.add(answered?'quiz-done':'quiz-pending')});
 const country=quiz.querySelector('[data-country="'+config.code+'"]');
 quiz.querySelector('.quiz-question').textContent=nameMode?'この国の名前は？':config.name+'はどこ？';
 if(nameMode){country.setAttribute('fill','#d3edb8');quiz.querySelector('.quiz-pins').style.display='none';title.textContent=originalTitle.replaceAll(config.name,'この国')}
 const notes=quiz.querySelector('.quiz-notes');
 const options=nameMode?config.options:['A','B','C'];
 let answered=false;
 function finish(choice){if(answered)return;answered=true;if(notes)notes.hidden=false;title.textContent=originalTitle;article.classList.remove('quiz-pending');article.classList.add('quiz-done');country.setAttribute('fill','#d3edb8');quiz.querySelectorAll('.quiz-choices button').forEach((b,i)=>{b.disabled=true;b.classList.toggle('right',i===1);b.classList.toggle('wrong',choice===i&&i!==1)});quiz.querySelector('.quiz-feedback').textContent=(choice===1?'正解！ ':choice===null?'':'正解は ')+(nameMode?config.name:'B：'+config.name);quiz.querySelector('.quiz-top strong').textContent=config.name;quiz.querySelector('.quiz-pins').style.display='none'}
 options.forEach((text,i)=>{const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=()=>finish(i);quiz.querySelector('.quiz-choices').append(b)});
 quiz.querySelector('.quiz-skip').onclick=()=>finish(null);
 article.querySelectorAll('nav .detail-open').forEach(b=>b.addEventListener('click',()=>finish(null)));
});

};
window.__gbInitCards(document);
