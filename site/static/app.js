const mobileToggle=document.querySelector('.menu-toggle');
const mobileNav=document.querySelector('#mobile-nav');
mobileToggle.addEventListener('click',()=>{const open=mobileToggle.getAttribute('aria-expanded')!=='true';mobileToggle.setAttribute('aria-expanded',String(open));mobileToggle.setAttribute('aria-label',open?'ปิดเมนู':'เปิดเมนู');mobileNav.hidden=!open;});
mobileNav.querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>{mobileNav.hidden=true;mobileToggle.setAttribute('aria-expanded','false');mobileToggle.setAttribute('aria-label','เปิดเมนู');}));
const interestButtons=[...document.querySelectorAll('.interest-options button')];
const selectedText=document.querySelector('.selected-topic');
const copyButton=document.querySelector('.copy-interest');
let selected=new Set();
function updateInterest(){interestButtons.forEach(b=>b.setAttribute('aria-pressed',String(selected.has(b.textContent))));selectedText.textContent=selected.size?'หัวข้อที่สนใจ: '+[...selected].join(' / '):'เลือกหัวข้อที่คุณสนใจได้มากกว่าหนึ่งเรื่อง';copyButton.disabled=selected.size===0;copyButton.textContent='คัดลอกข้อความสำหรับสอบถาม';}
function openDialog(id){const dialog=document.getElementById(id);if(dialog&&!dialog.open)dialog.showModal();}
document.querySelectorAll('[data-open]').forEach(b=>b.addEventListener('click',()=>openDialog(b.dataset.open)));
document.querySelectorAll('dialog').forEach(d=>{d.querySelector('.dialog-close').addEventListener('click',()=>d.close());d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}});});
interestButtons.forEach(b=>b.addEventListener('click',()=>{selected.has(b.textContent)?selected.delete(b.textContent):selected.add(b.textContent);updateInterest();}));
function chooseService(name){selected=new Set([interestButtons.some(b=>b.textContent===name)?name:'ปรึกษาเรื่องอื่น']);updateInterest();openDialog('appointment');}
document.querySelectorAll('[data-service]').forEach(b=>b.addEventListener('click',()=>chooseService(b.dataset.service)));
const cards=[...document.querySelectorAll('.service-card')];
function activateCard(card){cards.forEach(c=>{const active=c===card;const details=c.querySelector('.service-card-details');c.classList.toggle('active',active);c.querySelector('.card-select').setAttribute('aria-expanded',String(active));details.setAttribute('aria-hidden',String(!active));details.inert=!active;});}
cards.forEach(card=>{const button=card.querySelector('.card-select');button.addEventListener('click',()=>activateCard(card.classList.contains('active')?null:card));button.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();const step=e.key==='ArrowRight'?1:-1;const next=cards[(cards.indexOf(card)+step+cards.length)%cards.length];activateCard(next);next.querySelector('.card-select').focus();}});});
copyButton.addEventListener('click',async()=>{const message='สวัสดีค่ะ/ครับ สนใจสอบถามเรื่อง '+[...selected].join(', ')+' รบกวนแนะนำขั้นตอนการนัดหมายด้วยค่ะ/ครับ';try{await navigator.clipboard.writeText(message);copyButton.textContent='คัดลอกข้อความแล้ว';selectedText.textContent='นำข้อความไปวางในช่องทางติดต่อของคลินิกได้เลย';}catch{selectedText.textContent=message;copyButton.textContent='เลือกคัดลอกข้อความด้านบนได้เลย';}});
