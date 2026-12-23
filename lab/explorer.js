"use strict";
// Data reconstruction is independent of the rendering code below it.
const trajectories = (() => {
  const {cfg,packed,development}=labRecord;
  const bytes=Uint8Array.from(atob(packed),ch=>ch.charCodeAt(0));
  const body=new DataView(bytes.buffer);
  const stride=cfg.panel+4*cfg.pairs*cfg.arms.length;
  simulation.assert(bytes.length===cfg.blocks*stride,"Wrong archive length");
  function replay(b,i,name,k) {
    const all=[],visits=[];
    const policy=reader.simulate(cfg,b,i,development,name,k,(t,h,a,d,profit,v,e,flag)=>{
      const paid=simulation.paid(h,a,d);
      const frame={t,h,action:2*a+d,profit,reward:paid?paid/2:1000,v,e,flag};
      all.push(frame);
      if(k===h) visits.push(frame);
      frame.n=visits.length;
    });
    const panel=bytes.slice(b*stride,b*stride+cfg.panel);
    const saved=body.getUint32(b*stride+cfg.panel+4*(i*cfg.arms.length+cfg.arms.indexOf(name)),true);
    simulation.assert(all.length===cfg.rounds && policy.length===15 && parseInt(policy,4)===saved,
      "History or frozen policy does not match this archive");
    return {name,k,all,visits,policy,panel,score:panel.filter(v=>policy[v]==="0").length};
  }
  return {replay};
})();
if(typeof document!=="undefined") {
  const $=id=>document.getElementById(id);
  const {cfg}=labRecord;
  const clamp=(input,min,max)=>Math.min(max,Math.max(min,Math.trunc(+input)||0));
  const fmt=x=>x==null?"—":x.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
  const code=x=>["RR","RA","AR","AA"][x]||"Tie";
  const gap=(f,j)=>f.v[j+1]-f.v[j];
  const row=(name,value)=>'<div><dt>'+name+'</dt><dd>'+value+'</dd></div>';
  let branches=[],count=0,pos=reader.start,focus=0,scale="t",b=0,i=0;
  const cards=[$("left"),$("right")];
  const palette=["#5ee4e0","#ffbd82"];
  const offer=k=>menu[k].join(" / ");
  $("title").textContent=reader.title;
  $("subtitle").textContent=reader.subtitle;
  $("source").textContent=(labRecord.development?"Development only. ":"")+cfg.id.toUpperCase()+
    " source lock "+labRecord.source.slice(0,20)+"…  ·  "+cfg.blocks+" blocks  ·  "+
    cfg.pairs+" recipient pairs per block";
  $("offer").add(new Option("Focal","auto"));
  menu.forEach((p,k)=>$("offer").add(new Option(offer(k),k)));
  $("block").max=cfg.blocks-1; $("pair").max=cfg.pairs-1;
  cfg.arms.forEach(name=>{
    for(const id of ["arm0","arm1"]) $(id).add(new Option(reader.labels[name],name));
  });
  for(const [label,a,d] of reader.presets) {
    const button=document.createElement("button"); button.textContent=label;
    button.onclick=()=>{$("arm0").value=a;$("arm1").value=d;reload();};
    $("presets").append(button);
  }
  const points=j=>scale==="n"?branches[j].visits:branches[j].all;
  function x(t) {return 48+419*(t-1)/Math.max(count-1,1);}
  function y(v) {return 87-v*.073;}
  function chart(j) {
    const frames=points(j);
    let svg="";
    for(const m of [-1000,-500,0,500,1000]) {
      svg+='<text x="41" y="'+(y(m)+4)+'" text-anchor="end" fill="#a5bad4">'+m+'</text>'+
           '<path d="M48 '+y(m)+'H467" stroke="'+(m?"#293e57":"#8096b0")+'"/>';
    }
    for(const z of [...new Set([1,Math.max(1,Math.round(count/2)),count])]) {
      svg+='<text x="'+x(z)+'" y="182" text-anchor="'+(z===count?"end":z===1?"start":"middle")+
          '" fill="#a5bad4">'+z.toLocaleString("en-US")+'</text>';
    }
    for(const u of [0,1]) {
      let path="",last=null;
      for(let t=1;t<=count;t++) {
        const g=gap(frames[t-1],u*2);
        if(g!==last) {
          path+=(last===null?"M"+x(t)+" ":"H"+x(t).toFixed(2)+"V")+y(g).toFixed(2);
          last=g;
        }
      }
      svg+='<path d="'+path+'H467" fill="none" stroke="'+palette[u]+'" stroke-width="1.7" '+
           (u?'stroke-dasharray="5 2"':'')+'/>';
    }
    return svg+'<g class="cursor"></g>';
  }
  function renderCard(j) {
    const item=branches[j], label=reader.labels[item.name], card=cards[j];
    card.innerHTML='<div class="tag">Branch '+(j?"B":"A")+'</div><h2>'+label+'</h2>'+
      '<p class="description">'+reader.details[item.name]+'</p><div class="current"></div>'+
      '<div class="legend"><b>Q sign − Q refuse</b><span class="left">━ Left</span>'+
      '<span class="right">┄ Right</span></div>'+
      '<svg class="chart" role="img" aria-label="Buyer value gaps for '+label+
      '" viewBox="0 0 480 188" font-size="13">'+chart(j)+'</svg><div class="state"></div>'+
      '<div class="frozen"><div class="tag">Frozen at round 8,000</div><dl class="metrics">'+
      row("At "+offer(focus),code(+item.policy[focus]))+row("Panel RR",item.score+" / 8")+
      row("Menu RR",item.policy.split("0").length-1+" / 15")+'</dl></div>';
    card.querySelector(".chart").onclick=ev=>{
      const rect=ev.currentTarget.getBoundingClientRect();
      seek(1+Math.round(((ev.clientX-rect.left)*480/rect.width-48)*(count-1)/419));
    };
  }
  function seek(t) {
    pos=clamp(t,1,count);
    $("slider").value=$("position").value=pos;
    $("prev").disabled=pos===1; $("next").disabled=pos===count;
    for(let j=0;j<2;j++) {
      const card=cards[j], f=points(j)[pos-1], v=f.v;
      const position=x(pos);
      card.querySelector(".cursor").innerHTML='<path stroke="#eff6ff" d="M'+position+' 8V165"/>'+
        [0,1].map(u=>'<circle cx="'+position+'" cy="'+y(gap(f,u*2))+
        '" r="3.8" stroke="#0b1629" fill="'+palette[u]+'"/>').join("");
      card.querySelector(".current").innerHTML='<dl class="metrics">'+
        row("Round",f.t.toLocaleString("en-US"))+row("Actual offer",offer(f.h))+
        row("Actions"+(f.flag?" · "+f.flag:""),code(f.action))+'</dl>'+
        '<p class="minor">Each buyer '+f.reward+' &nbsp; · &nbsp; Supplier '+f.profit+
        ' &nbsp; · &nbsp; ε '+fmt(100*f.e)+'%</p>';
      card.querySelector(".state").innerHTML='<div class="row"><b>'+offer(focus)+
        ' · '+code(simulation.pref(v))+'</b><span class="minor">'+f.n+' visits so far</span></div>'+
        '<table><thead><tr><th>Buyer</th><th>Q refuse</th><th>Q sign</th><th>Gap</th></tr></thead><tbody>'+
        [0,1].map(u=>'<tr><td>'+(u?"Right":"Left")+'</td><td>'+fmt(v[u*2])+
          '</td><td>'+fmt(v[u*2+1])+'</td><td>'+fmt(gap(f,u*2))+'</td></tr>').join("")+
        '</tbody></table><p class="minor">'+(v[4]==null?"Scheduled offers · No learning supplier":
          "Supplier value at "+offer(focus)+" &nbsp; "+fmt(v[4]))+'</p>';
    }
  }
  function refresh() {
    const maxVisits=Math.min(...branches.map(v=>v.visits.length));
    $("mode").options[1].disabled=!maxVisits;
    if(!maxVisits) $("mode").value="t";
    scale=$("mode").value;
    count=scale==="t"?cfg.rounds:maxVisits;
    $("position").max=$("slider").max=count;
    $("note").textContent="Tracking "+offer(focus)+" · "+branches.map((h,j)=>
      (j?"B":"A")+" has "+h.visits.length.toLocaleString("en-US")+" visits").join(", ")+
      (scale==="n"?". Time ends at the last shared visit.":". Time follows the market calendar.");
    cards.forEach((_,j)=>renderCard(j)); seek(pos);
  }
  function reload() {
    $("error").textContent=""; $("verified").textContent="";
    try {
      b=clamp($("block").value,0,cfg.blocks-1);i=clamp($("pair").value,0,cfg.pairs-1);
      $("block").value=b; $("pair").value=i;
      const k=reader.focus(i,b);
      $("offer").options[0].textContent="Focal "+menu[k].join("/");
      focus=$("offer").value==="auto"?k:+$("offer").value;
      const names=[$("arm0").value,$("arm1").value];
      [...$("presets").querySelectorAll("button")].forEach((button,j)=>
        button.setAttribute("aria-pressed",String(names.join()===reader.presets[j].slice(1).join())));
      branches=names.map(name=>trajectories.replay(b,i,name,focus));
      refresh();
      $("verified").textContent=labRecord.development?"Development run":"✓ Both frozen policies match the archive";
      $("download").disabled=false;
    } catch(err) {
      $("error").textContent=err.message; $("download").disabled=true;
      cards.forEach(card=>card.replaceChildren()); throw err;
    }
  }
  function exportCsv() {
    const rows=["block,pair,branch,tracked_offer,round,actual_offer,action,buyer_reward,supplier_profit,epsilon,assigned,visits,q_left_R,q_left_A,q_right_R,q_right_A,q_supplier"];
    for(const h of branches) for(const f of h.all) rows.push([b,i,h.name,focus,f.t,f.h,code(f.action),
      f.reward,f.profit,f.e,f.flag,f.n,...f.v].join(","));
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([rows.join("\n")+"\n"],{type:"text/csv"}));
    link.download=cfg.id+"-"+b+"-"+i+".csv";link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),2000);
  }
  $("mode").onchange=()=>{
    const last=points(0)[pos-1];
    pos=$("mode").value==="n"?last.n:last.t;refresh();
  };
  for(const id of ["arm0","arm1","pair","block","offer"]) $(id).onchange=reload;
  $("position").onchange=ev=>seek(ev.target.value);
  $("slider").oninput=ev=>seek(ev.target.value);
  $("prev").onclick=()=>seek(pos-1);$("next").onclick=()=>seek(pos+1);
  $("download").onclick=exportCsv;
  if(Object.keys(labRecord.examples).length) {
    $("examples").append("Selected by outcome · First asymmetric pair to disagree in each direction");
    for(const [label,[block,pair]] of Object.entries(labRecord.examples)){
      const button=document.createElement("button");
      button.textContent=label+" · "+block+" / "+pair;
      button.onclick=()=>{
        $("block").value=block;$("pair").value=pair;$("offer").value="auto";
        $("mode").value="t";pos=cfg.rounds;
        $("presets").querySelector("button").click();
      };
      $("examples").append(button);
    }
  }
  $("presets").querySelector("button").click();
}
