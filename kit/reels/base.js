const $=q=>document.querySelector(q),cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const ease=x=>1-Math.pow(1-cl(x),3),seg=(t,a,d)=>ease((t-a)/d),lin=(t,a,d)=>cl((t-a)/d);
const nf=(x,n=0)=>x.toLocaleString('fr-BE',{minimumFractionDigits:n,maximumFractionDigits:n}).replace(/[\u202f\u00a0.]/g,m=>m=='.'?'\u00a0':'\u00a0');
function up(q,t,a,dy=50){const e=$(q),k=seg(t,a,.45);e.style.opacity=k;e.style.transform=`translateY(${(1-k)*dy}px)`}
function scenes(t,L){L.forEach(([q,a,b],i)=>{const last=i==L.length-1;$(q).style.opacity=(t<a||t>=b&&!last)?0:Math.min(i?lin(t,a,.2):1,last?1:1-lin(t,b-.2,.2))})}
window.ready=async()=>{await document.fonts.load('600 40px O','1€');await document.fonts.load('400 40px O','1€');await document.fonts.load('500 40px O','1€');await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))};
