// Optional smoke test in a local headless Chromium. Run with CHROME=/path/to/chrome.
"use strict";
const {spawn}=require("node:child_process"), fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url"),assert=require("node:assert/strict"),os=require("node:os");
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"lab-browser-"));
const file=process.argv[2], chrome=process.env.CHROME || "chromium";
const browser=spawn(chrome,["--headless","--no-first-run","--no-default-browser-check",
  "--disable-background-networking","--disable-extensions","--disable-gpu","--disable-dev-shm-usage",
  "--user-data-dir="+dir,"--remote-debugging-pipe","about:blank"],
  {stdio:["ignore","ignore","ignore","pipe","pipe"]});
const callbacks=new Map(),errors=[];
let serial=0,buffer="";
browser.stdio[4].setEncoding("utf8").on("data",part=>{
  buffer+=part;
  while(buffer.includes("\0")) {
    const end=buffer.indexOf("\0"), msg=JSON.parse(buffer.slice(0,end));
    buffer=buffer.slice(end+1);
    if(msg.method==="Runtime.exceptionThrown") errors.push(msg.params.exceptionDetails);
    if(callbacks.has(msg.id)) { callbacks.get(msg.id)(msg); callbacks.delete(msg.id); }
  }
});
function send(method,params={},sessionId) {
  return new Promise((resolve,reject)=>{
    callbacks.set(++serial,m=>m.error?reject(Error(m.error.message)):resolve(m.result));
    browser.stdio[3].write(JSON.stringify({id:serial,method,params,sessionId})+"\0");
  });
}
const timer=setTimeout(()=>{console.error("Timed out");browser.kill();process.exitCode=1;},90000);
async function run(){
  const {targetId}=await send("Target.createTarget",{url:"about:blank"});
  const {sessionId}=await send("Target.attachToTarget",{targetId,flatten:true});
  const call=(m,p)=>send(m,p,sessionId);
  const evaluate=async expression=>{
    const x=await call("Runtime.evaluate",{expression,returnByValue:true});
    if(x.exceptionDetails) throw Error(JSON.stringify(x.exceptionDetails));
    return x.result.value;
  };
  await call("Page.enable");await call("Runtime.enable");
  await call("Page.navigate",{url:pathToFileURL(path.resolve(file)).href});
  for(let j=0;j<150;j++){
    if(await evaluate("!!document.querySelector('#verified')?.textContent")) break;
    if(errors.length) throw Error(JSON.stringify(errors));
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  assert.deepEqual(errors,[]);
  assert.match(await evaluate("document.querySelector('#verified').textContent"),/match|Development/);
  for(const width of [1180,390]){
    await call("Emulation.setDeviceMetricsOverride",{width,height:1050,deviceScaleFactor:1,mobile:false});
    const height=await evaluate("document.body.scrollHeight+40");
    assert.ok(await evaluate("document.documentElement.scrollWidth <= innerWidth"),"overflow at "+width);
    if(process.argv[3]){
      const {data}=await call("Page.captureScreenshot",{format:"png",
        captureBeyondViewport:true,clip:{x:0,y:0,width,height,scale:1}});
      fs.writeFileSync(process.argv[3]+"-"+width+".png",Buffer.from(data,"base64"));
    }
  }
  const state=await evaluate(`(()=>{
    const el=id=>document.getElementById(id);
    const change=(id,v)=>{el(id).value=v;el(id).dispatchEvent(new Event("change"));};
    change("block",labRecord.cfg.blocks-1);change("pair",labRecord.cfg.pairs-1);
    change("mode","n");change("position",2);el("next").click();
    const visit=[...document.querySelectorAll(".state b")].map(e=>e.innerText);
    const t=+el("position").value;
    for(const button of el("presets").querySelectorAll("button"))button.click();
    change("offer",6); change("mode","t"); change("position",8000);
    let size=0;
    URL.createObjectURL=blob=>{size=blob.size;return "#";};
    HTMLAnchorElement.prototype.click=()=>{};
    el("download").click();
    return {visit,t,size,error:el("error").textContent,
            atEnd:el("next").disabled,charts:document.querySelectorAll(".chart").length};
  })()`);
  assert.equal(state.t,3);assert.equal(state.visit.length,2);
  assert.ok(state.atEnd && state.size>500000 && state.charts===2 && !state.error);
  assert.deepEqual(errors,[]);
  console.log(file,"desktop and mobile layout, branch changes, synchronized navigation and CSV",state);
}
run().catch(err=>{console.error(err);process.exitCode=1;}).finally(()=>{
  clearTimeout(timer);browser.kill();
});
