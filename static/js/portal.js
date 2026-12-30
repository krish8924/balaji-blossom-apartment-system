"use strict";
document.addEventListener("DOMContentLoaded",()=>{
  if(window.lucide) lucide.createIcons();
  const sidebar=document.querySelector("#sidebar"), overlay=document.querySelector("#sidebar-backdrop"), toggle=document.querySelector("#sidebar-toggle");
  const setMenu=open=>{sidebar?.classList.toggle("open",open);overlay?.classList.toggle("visible",open);toggle?.setAttribute("aria-expanded",String(open));};
  toggle?.addEventListener("click",()=>setMenu(!sidebar.classList.contains("open")));
  overlay?.addEventListener("click",()=>setMenu(false));
  document.addEventListener("keydown",e=>{if(e.key==="Escape")setMenu(false)});
  document.querySelectorAll(".navigation a").forEach(a=>a.addEventListener("click",()=>{setMenu(false); document.querySelector(".page-content")?.classList.add("leaving")}));
  document.querySelectorAll("form[data-review]").forEach(form=>{
    const action=form.elements.action,note=form.elements.review_note;
    const check=()=>{note.required=action.value==="rejected"};
    action.addEventListener("change",check);check();
  });
  document.querySelectorAll("form").forEach(form=>form.addEventListener("submit",event=>{
    const btn=event.submitter;
    if(btn?.dataset.confirm&&!window.confirm(btn.dataset.confirm)){event.preventDefault();return}
    if(event.defaultPrevented||form.hasAttribute("data-no-loading")||!btn)return;
    // Delay disable until form values (including a named submitter) have been captured.
    btn.setAttribute("aria-busy","true");btn.classList.add("submitting");
    if(!btn.name){btn.innerHTML='<span class="spinner-border" role="status" aria-hidden="true"></span> Working…';setTimeout(()=>btn.disabled=true,0)}
  }));
  window.addEventListener("pageshow",event=>{if(event.persisted)window.location.reload()});
  const dataNode=document.querySelector("#chart-data");
  if(!dataNode||!window.Chart)return;
  Chart.register({id:"emptyValues",afterDraw(chart){const datasets=chart.data.datasets||[];
    if(datasets.some(ds=>ds.data.some(v=>Number(v)>0)))return;
    const area=chart.chartArea;if(!area)return;
    const {ctx}=chart;ctx.save();ctx.font='600 13px "Segoe UI", Arial, sans-serif';ctx.fillStyle="#8192a6";
    ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText("No payments recorded yet",(area.left+area.right)/2,(area.top+area.bottom)/2);
    ctx.restore();
  }});
  const d=JSON.parse(dataNode.textContent), motion=!matchMedia("(prefers-reduced-motion: reduce)").matches;
  Chart.defaults.font.family='Inter, "Segoe UI", Arial, sans-serif';
  Chart.defaults.font.size=11;Chart.defaults.color="#687b92";
  const base={responsive:true,maintainAspectRatio:false,animation:motion?{duration:650}:false,plugins:{legend:{position:"bottom",labels:{usePointStyle:true,boxWidth:8,padding:15}}}};
  const axis={x:{grid:{display:false}},y:{beginAtZero:true,grid:{color:"#edf1f6"},ticks:{precision:0}}};
  function chart(id,type,data,opts={}){const el=document.getElementById(id);if(el)new Chart(el,{type,data,options:{...base,...opts}})}
  chart("monthlyChart","bar",{labels:d.labels,datasets:[{label:"Verified (INR)",data:d.collection,backgroundColor:"#3c75db",borderRadius:5,maxBarThickness:28}]},{scales:axis,plugins:{legend:{display:false}}});
  chart("statusChart","doughnut",{labels:["Verified","Pending"],datasets:[{data:d.verified,backgroundColor:["#2a9b6a","#e7b34a"],borderWidth:0,hoverOffset:5}]},{cutout:"69%"});
  chart("comparisonChart","bar",{labels:d.labels,datasets:[{label:"Verified",data:d.billed,backgroundColor:"#3d78dc",borderRadius:4},{label:"Outstanding",data:d.outstanding,backgroundColor:"#e5b75c",borderRadius:4}]},{scales:axis});
  chart("occupancyChart","bar",{labels:["Wing A","Wing B"],datasets:[{label:"Occupied",data:d.occupancy,backgroundColor:"#2d9e71",borderRadius:4},{label:"Vacant",data:d.occupancy.map(n=>24-n),backgroundColor:"#d5e2f4",borderRadius:4}]},{indexAxis:"y",scales:{x:{stacked:true,beginAtZero:true,max:24,grid:{color:"#edf1f6"}},y:{stacked:true,grid:{display:false}}}});
});
