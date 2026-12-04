let accessKey = sessionStorage.getItem("mk_access_key") || "";
let activeBot = null;
const $ = id => document.getElementById(id);
async function api(path, options={}) {
  const headers = {"Content-Type":"application/json","X-Panel-Key":accessKey,...(options.headers||{})};
  const r = await fetch(path,{...options,headers});
  const data = await r.json().catch(()=>({detail:"Unexpected server response"}));
  if(!r.ok) throw new Error(data.detail || "Request failed");
  return data;
}
function showPage(page){
  document.querySelectorAll(".page").forEach(x=>x.classList.add("hidden"));
  $(page+"Page").classList.remove("hidden");
  document.querySelectorAll(".nav").forEach(x=>x.classList.toggle("active",x.dataset.page===page));
  $("pageTitle").textContent=page==="bots"?"My Bots":page==="console"?"System Console":"Dashboard";
  if(page==="bots") loadBots(); if(page==="console") loadLogs();
}
document.querySelectorAll(".nav").forEach(b=>b.onclick=()=>showPage(b.dataset.page));
function openModal(id){$(id).classList.remove("hidden")}
function closeModals(){document.querySelectorAll(".modal").forEach(m=>m.classList.add("hidden"))}
document.querySelectorAll("[data-close]").forEach(b=>b.onclick=closeModals);
$("setKey").onclick=()=>{const v=prompt("Enter the Panel Access Key configured in Render:");if(v!==null){accessKey=v;sessionStorage.setItem("mk_access_key",v);loadBots();}};
["heroAdd","quickAdd","addBotBtn"].forEach(id=>$(id).onclick=()=>{ $("verifyFeedback").textContent=""; $("botToken").value="";openModal("addModal");});
$("verifyBtn").onclick=async()=>{
  const token=$("botToken").value.trim(); if(!token){$("verifyFeedback").textContent="Enter your BotFather token.";return;}
  $("verifyBtn").disabled=true;$("verifyFeedback").textContent="Checking token with Telegram...";
  try{const b=await api("/api/verify-token",{method:"POST",body:JSON.stringify({token})});$("verifyFeedback").textContent=`Added @${b.username}`;$("botToken").value="";await loadBots();setTimeout(closeModals,700);}
  catch(e){$("verifyFeedback").textContent=e.message;}finally{$("verifyBtn").disabled=false;}
};
async function loadBots(){
  try{const bots=await api("/api/bots");$("totalBots").textContent=bots.length;
    $("botList").innerHTML=bots.length?bots.map(b=>`<article class="bot-card"><h4>${esc(b.bot_name)}</h4><p>@${esc(b.username)}</p><span class="badge">${esc(b.status)}</span><div class="bot-actions"><button class="outline" onclick="editBot('${b.id}')">SETTINGS</button><button class="outline" onclick="removeBot('${b.id}')">DELETE</button></div></article>`).join(""):'<div class="panel">No bots connected yet. Click ADD BOT to connect your first bot.</div>';
  }catch(e){$("botList").innerHTML=`<div class="panel">${esc(e.message)}<br><br>Use “Panel Access Key” and enter the Render environment value.</div>`;}
}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
window.editBot=async id=>{try{activeBot=await api("/api/bots/"+id);$("codeBotName").textContent=activeBot.bot_name+" · @"+activeBot.username;$("botCode").value=activeBot.code||"";$("codeFeedback").textContent="";openModal("codeModal");}catch(e){alert(e.message)}};
$("saveCode").onclick=async()=>{try{await api(`/api/bots/${activeBot.id}/code`,{method:"PUT",body:JSON.stringify({code:$("botCode").value})});$("codeFeedback").textContent="Saved. Custom code is stored but not executed in this starter.";}catch(e){$("codeFeedback").textContent=e.message;}};
async function action(a){if(!activeBot)return;try{let r=await api(`/api/bots/${activeBot.id}/action`,{method:"POST",body:JSON.stringify({action:a})});$("codeFeedback").textContent=r.message;await loadBots();}catch(e){$("codeFeedback").textContent=e.message;}}
$("startBot").onclick=()=>action("start");$("stopBot").onclick=()=>action("stop");
window.removeBot=async id=>{if(!confirm("Delete this bot from the panel?"))return;try{await api("/api/bots/"+id,{method:"DELETE"});loadBots()}catch(e){alert(e.message)}};
async function loadLogs(){try{const d=await api("/api/logs");$("consoleOutput").textContent=d.lines.join("\n")}catch(e){$("consoleOutput").textContent=e.message}}
$("refreshLogs").onclick=loadLogs;
async function health(){try{await api("/api/bots");$("apiState").textContent="ONLINE";$("serverStatus").textContent="ONLINE"}catch(e){$("apiState").textContent="LOCKED";$("serverStatus").textContent="ONLINE"}}
health();loadBots();
