#!/usr/bin/env python3
"""
web/patch_main.py - Dynamic patcher for web/main.js (Antigravity v2.40.0 Android UI).

Applies upstream v2.40.0 Android patches plus:
- Universal & In-Conversation Search + Jump-to-Highlight + Mobile/Desktop Search HUD
- True Network Connectivity check (isNetworkConnected)
- Native Android Select-All helper in Lexical editor
"""

import os
import re
import sys


def must_replace(content, old, new, label):
    cnt = content.count(old)
    if cnt != 1:
        raise RuntimeError(f"[web-patch-2.40.0] expected count=1 for {label}, got {cnt}")
    print(f"  [OK] {label}")
    return content.replace(old, new, 1)


LOADER_INIT_V3 = (
    'typeof window!=="undefined"&&!window.__agMpSmartV3&&('
    'window.__agMpSmartV3=!0,'
    'window.__agLoadMarketplaceCatalog=()=>{'
    'if(window.__agMpCatalog)return Promise.resolve(window.__agMpCatalog);'
    'if(window.__agMpCatalogPromise)return window.__agMpCatalogPromise;'
    'window.__agMpCatalogPromise=(async()=>{'
    'var base={featured:[],search:{customizations:[],groups:[]},details:{}};'
    'try{'
    'var r=await fetch("/marketplace_catalog.json");'
    'if(r.ok){var j=await r.json();base=j||base}'
    '}catch(_){}'
    'try{'
    'if(window.Android&&window.Android.getMarketplaceCatalogJson){'
    'var raw=window.Android.getMarketplaceCatalogJson();'
    'if(raw){'
    'var nat=JSON.parse(raw);'
    'if(nat&&nat.customizations){'
    'var seen=new Set((base.search.customizations||[]).map(x=>x.id));'
    'for(var c of nat.customizations){'
    'if(!seen.has(c.id)){seen.add(c.id);base.search.customizations.push(c)}'
    '}'
    '}'
    '}'
    '}'
    '}catch(_e){}'
    'window.__agMpCatalog=base;'
    'return base;'
    '})();'
    'return window.__agMpCatalogPromise;'
    '})'
)

NEW_MP_BLOCK_V3 = (
    'searchMarketplace:async u=>{' + LOADER_INIT_V3 + ';'
    'var _SMR=Eha.file.messages.find(m=>m.name==="SearchMarketplaceResponse"),'
    '_q=(u.query??"").trim().toLowerCase(),_gid=u.groupId??"",_pt=u.pageToken??"";'
    'var [_cat,_sr]=await Promise.all([window.__agLoadMarketplaceCatalog().catch(()=>null),_gid==="built-for-android"?Promise.resolve(null):g(x=>x.searchMarketplace(zc(Eha,{query:u.query??"",groupId:_gid,pageToken:_pt}))).catch(()=>null)]);'
    'try{var _allCat=(_cat&&_cat.search&&_cat.search.customizations)||[],_allGrps=(_cat&&_cat.search&&_cat.search.groups)||[],_hasLive=!!(_sr&&_sr.customizations&&_sr.customizations.length>0);'
    'if(_pt&&_hasLive){var _natRaw=_allCat.filter(x=>x._androidNative);if(_natRaw.length>0){var _natMsg=Wf(_SMR,{customizations:_natRaw,groups:[]},{ignoreUnknownFields:!0}),_nm=new Map((_natMsg.customizations||[]).map(x=>[x.id,x]));_sr.customizations=_sr.customizations.map(x=>_nm.get(x.id)||x)}return _sr}'
    'var _srcItems=_hasLive?_allCat.filter(x=>x._androidNative):_allCat,_srcGrps=_hasLive?_allGrps.filter(x=>x.id==="built-for-android"||x._androidNative):_allGrps;'
    'if(_gid){var _g=_allGrps.find(x=>x.id===_gid);_srcItems=_g?_srcItems.filter(x=>_g.memberIds&&_g.memberIds.includes(x.id)):[]}'
    'if(_q){_srcItems=_srcItems.filter(x=>(x.displayName||"").toLowerCase().includes(_q)||(x.id||"").toLowerCase().includes(_q)||(x.description||"").toLowerCase().includes(_q))}'
    'var _localMsg=Wf(_SMR,{customizations:_srcItems,groups:_q||_gid?[]:_srcGrps},{ignoreUnknownFields:!0});'
    'if(_hasLive){var _fullNatMsg=Wf(_SMR,{customizations:_allCat.filter(x=>x._androidNative),groups:[]},{ignoreUnknownFields:!0}),_natById=new Map((_fullNatMsg.customizations||[]).map(x=>[x.id,x])),_seen=new Set((_localMsg.customizations||[]).map(x=>x.id)),_merged=(_localMsg.customizations||[]).slice();'
    'for(var _it of _sr.customizations){var _rep=_natById.get(_it.id)||_it;if(!_seen.has(_rep.id)){_seen.add(_rep.id);_merged.push(_rep)}}'
    'var _gSeen=new Set((_localMsg.groups||[]).map(x=>x.id)),_mGrps=_q||_gid?[]:(_localMsg.groups||[]).slice();'
    'if(!_q&&!_gid&&_sr.groups){for(var _gp of _sr.groups){if(!_gSeen.has(_gp.id)){_gSeen.add(_gp.id);_mGrps.push(_gp)}}}'
    '_localMsg.customizations=_merged;_localMsg.groups=_mGrps;_localMsg.nextPageToken=_sr.nextPageToken||""}'
    'return _localMsg}catch(_e2){return _sr||Wf(_SMR,{customizations:[],groups:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceCustomization:async u=>{' + LOADER_INIT_V3 + ';'
    'var _GCR=Hha.file.messages.find(m=>m.name==="GetMarketplaceCustomizationResponse"),'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_localItem=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===u.id),_localDet=(_cat&&_cat.details&&_cat.details[u.id])||(_localItem?{customization:_localItem}:null);'
    'if((_localItem&&_localItem._androidNative)||(_localDet&&_localDet.customization&&_localDet.customization._androidNative)){return Wf(_GCR,_localDet,{ignoreUnknownFields:!0})}'
    'try{var _gr=await g(x=>x.getMarketplaceCustomization(zc(Hha,{id:u.id,includePreview:u.includePreview??!1})));if(_gr&&_gr.customization)return _gr}catch(_e){}'
    'return Wf(_GCR,_localDet||{},{ignoreUnknownFields:!0})},'
    'getMarketplaceBundles:async u=>{var _GBR=Dha.file.messages.find(m=>m.name==="GetMarketplaceBundlesResponse");try{return await g(x=>x.getMarketplaceBundles(zc(Dha,{ids:u.ids??[]})))}catch(_e){return Wf(_GBR,{bundles:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceFeatured:async()=>{' + LOADER_INIT_V3 + ';'
    'var _GFR=Fha.file.messages.find(m=>m.name==="GetMarketplaceFeaturedResponse");'
    'try{var _fr=await g(u=>u.getMarketplaceFeatured(zc(Fha,{})));if(_fr&&_fr.featured&&_fr.featured.length>0)return _fr}catch(_e){}'
    'try{var _cat=await window.__agLoadMarketplaceCatalog();return Wf(_GFR,{featured:((_cat&&_cat.featured)||[]).filter(x=>x.id!=="android-featured-hero"),customizations:(_cat&&_cat.search&&_cat.search.customizations)||[]},{ignoreUnknownFields:!0})}catch(_e2){return Wf(_GFR,{featured:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getOnboardingPersonas:async()=>g(u=>u.getOnboardingPersonas(zc(Gha,{}))),'
    'installCustomization:async u=>{' + LOADER_INIT_V3 + ';'
    'var _ICR=Iha.file.messages.find(m=>m.name==="InstallCustomizationResponse"),'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_c=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===u.id),_pname=(u.id||"").split("/").pop(),_url=(_c&&_c.source&&_c.source.archive&&_c.source.archive.url)||"",_mp=(_c&&_c.marketplace)||"antigravity-plugins-official",_ver=(_c&&_c.version)||"1.0.0",_isNat=!!(_c&&_c._androidNative)||["agy-video-studio","agy-office-studio","agy-device-hub","craft-anything","chrome-devtools-plugin","android-cli-plugin","science"].includes(_pname);'
    'if(_isNat&&window.Android&&window.Android.installMarketplacePlugin){try{var _njr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,u.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return Wf(_ICR,_njr,{ignoreUnknownFields:!0})}catch(_ne){}}'
    'try{var _ir=await g(x=>x.installCustomization(zc(Iha,{id:u.id,bundleId:u.bundleId})));if(_ir&&_ir.success){try{window.Android&&window.Android.postProcessInstalledPlugin&&window.Android.postProcessInstalledPlugin(_pname)}catch(_pe){}return _ir}}catch(_e){}'
    'try{if(window.Android&&window.Android.installMarketplacePlugin){var _jr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,u.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return Wf(_ICR,_jr,{ignoreUnknownFields:!0})}}catch(_e2){return Wf(_ICR,{success:!1,message:String(_e2)},{ignoreUnknownFields:!0})}'
    'return Wf(_ICR,{success:!1,message:"Marketplace install unavailable"},{ignoreUnknownFields:!0})},'
)


def patch_offline_access(content):
    """Fix 1: Allow accessing conversations without internet; do not force redirect to login/onboarding screen."""
    if "/*__agyOfflineAccessBypass*/" in content:
        return content

    # 1. In manager routing component: do not treat unauthenticated as fatal when offline
    old_m_check = 'm=p&&n&&(m==="signedOut"||m==="loginError"||m==="projectPicker"||m==="licensePicker");'
    new_m_check = (
        '/*__agyOfflineAccessBypass*/'
        'var _isOffline=(typeof window!=="undefined"&&window.Android&&window.Android.isNetworkConnected&&!window.Android.isNetworkConnected())||(typeof navigator!=="undefined"&&!navigator.onLine);'
        'm=!_isOffline&&p&&n&&(m==="signedOut"||m==="loginError"||m==="projectPicker"||m==="licensePicker");'
    )
    content = must_replace(content, old_m_check, new_m_check, "offline_bypass_manager_login_redirect")

    # 2. In manager-landing-layout: do not throw to /onboarding when offline
    old_before_load = 'beforeLoad:({context:c})=>{var d=c.onboardingState;c.hasOnboardingScreens&&d!==2&&(oed(),ied(),UQ({to:"/onboarding",search:iyb,replace:!0,throw:!0}))}'
    new_before_load = (
        'beforeLoad:({context:c})=>{var d=c.onboardingState;'
        'var _isOff=(typeof window!=="undefined"&&window.Android&&window.Android.isNetworkConnected&&!window.Android.isNetworkConnected())||(typeof navigator!=="undefined"&&!navigator.onLine);'
        '!_isOff&&c.hasOnboardingScreens&&d!==2&&(oed(),ied(),UQ({to:"/onboarding",search:iyb,replace:!0,throw:!0}))}'
    )
    content = must_replace(content, old_before_load, new_before_load, "offline_bypass_landing_layout_onboarding")

    # 3. In onDidRequestLoginFlow: bypass login redirection when offline
    old_login_req = 'var I=g?.onDidRequestLoginFlow?.(()=>{if(!mL(F.current)&&n){k(!0);let J=D.current;l({to:"/onboarding",replace:!0,search:L=>jyb(J,L.project)})}});'
    new_login_req = (
        'var I=g?.onDidRequestLoginFlow?.(()=>{'
        'var _isOff=(typeof window!=="undefined"&&window.Android&&window.Android.isNetworkConnected&&!window.Android.isNetworkConnected())||(typeof navigator!=="undefined"&&!navigator.onLine);'
        'if(!_isOff&&!mL(F.current)&&n){k(!0);let J=D.current;l({to:"/onboarding",replace:!0,search:L=>jyb(J,L.project)})}'
        '});'
    )
    content = must_replace(content, old_login_req, new_login_req, "offline_bypass_onDidRequestLoginFlow")

    return content


def patch_online_banner_fix(content):
    """Eliminate false-positive 'No internet' banner when Android network is connected."""
    if "/*__agyOnlineBannerFix*/" in content:
        return content
    old_banner = 'var the=({isOnline:a})=>a?null:F.createElement("div",{className:"w-full bg-muted px-3 flex-1 flex items-center gap-2"}'
    new_banner = (
        'var the=({isOnline:a})=>{/*__agyOnlineBannerFix*/try{'
        'if(typeof window!=="undefined"&&window.Android&&typeof window.Android.isNetworkConnected==="function"&&window.Android.isNetworkConnected())return null'
        '}catch(_e){}return a?null:F.createElement("div",{className:"w-full bg-muted px-3 flex-1 flex items-center gap-2"}'
    )
    if old_banner in content:
        content = must_replace(content, old_banner, new_banner, "online_banner_fix_v240")
        old_tail = 'F.createElement("span",{className:"text-foreground"},"No internet. Agent features may not work."));'
        new_tail = 'F.createElement("span",{className:"text-foreground"},"No internet. Agent features may not work."))};'
        content = must_replace(content, old_tail, new_tail, "online_banner_fix_tail_v240")
    return content


def patch_task_notifications(content):
    """Fix 3 & Fix 4: Multi-conversation task notifications & mute task completion sound."""
    if "__agyTaskProgressAlertsInjected_v2" in content:
        return content

    pattern = r"function G7a\(\)\{.*?\};(?=var H7a=)"
    if not re.search(pattern, content, re.DOTALL):
        raise RuntimeError("could not find G7a block in main.js")

    new_g7a = """function G7a(){/*__agyTaskProgressAlertsInjected_v2*/
var a=new Set,b=new Set,c,d="Antigravity",f={},g,h,k=()=>{},
_activeTasks=new Set,
l=(...p)=>{if(h===void 0)return!1;var q=new Set;p=p.filter(u=>!!u);for(var r=p.pop();r!==void 0;r=p.pop()){if(q.has(r)||q.size>=16)continue;q.add(r);if(h(r))return!0;(r=(r=k(r))&&Pl(r))&&p.push(r)}return!1},
m=p=>{
var q=new Map,r=[];
for(let [u,v]of p)p=v,q.set(p,u),r.push(p);
C7a(a,r,u=>{
var v=u.summary.workspaces?.[0]?.workspaceFolderAbsoluteUri,
w=u.step.step?.metadata?.sourceTrajectoryStepInfo?.cascadeId||q.get(u.summary)||u.summary.trajectoryId;
a:{
var x=u.step,y=x.step;
if(y){
var z=Nf(y).step;
if(z.case){
switch(z.case){
case "runCommand":y=z.value;z="Requesting your permission in Terminal:";y=`Command: ${y.commandLine}`;break;
case "openBrowserUrl":y=z.value;z="Requesting your permission to open URL:";y=`URL: ${y.url}`;break;
case "askQuestion":y=z.value;let A=y.questions?.length??0;z=A>1?"The agent has questions for you:":"The agent has a question for you:";y=y.questions?.[0]?.question||(A>1?"Click to respond to the questions.":"Click to respond to the question.");break;
default:z=y.requestedInteraction?.interaction,(y=z?.case==="permission"?z.value.resource?.target:void 0)?z="Requesting your permission:":(z="Action requires your attention",y="The agent is waiting for your input.")
}
v={id:x.stepIndex.toString()+w,title:z,body:y,payload:{cascadeId:w,workspaceUri:v,type:"request_action"}};
break a
}
}
v=void 0
}
x=Pl(u.summary)??void 0;
if(v&&!l(w,q.get(u.summary),x)){
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.postNotification==="function"){
window.Android.postNotification("task_alerts_completion",z||"Antigravity Task Alert",y||"Action requires your attention",w,!1,-1);
}
}catch(_){}
f.actionRequired&&g?.({soundFile:f.actionRequired});
c?.(v);
}
})
},
n=p=>{
for(let [q,r]of p){
p=q;
let u=r;
_activeTasks.delete(p);
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.cancelNotification==="function"){
window.Android.cancelNotification("cascade_prog_"+p,0);
}
}catch(_){}
if(u.latestExecutorTerminationReason===K.ExecutorTerminationReason.USER_CANCELED)continue;
if(l(p,Pl(u)??void 0))continue;
let v=u.annotations?.coordinator?WD(u):u.summary;
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.postNotification==="function"){
var _cTitle="Antigravity Task Completion",_cBody=v?`Agent finished: ${v}`:("Task completed in "+(u.title||"conversation"));
window.Android.postNotification("task_alerts_completion",_cTitle,_cBody,p,!1,-1);
}
}catch(_){}
c?.({id:`agent-finished-${p}-${u.stepCount??0}`,title:d,body:v?`Agent finished: ${v}`:"Agent finished",payload:{cascadeId:p,type:"request_action",workspaceUri:void 0}});
}
};
return p=>{
k=q=>lm(p.getState())[q];
return q=>r=>{
if(E7a.match(r)){
var u=r.payload,v=u.appName;
let w=u.soundFiles,x=u.playSound,y=u.isConversationInView;
if(w){w.cascadeDone="";}
c=u.sendNotification;
d=F7a(v);
f=w;
g=x;
h=y;
u=Object.entries(lm(p.getState()));
D7a(b,u.filter(([,z])=>!$l(z)),[]);
m(u.filter(([,z])=>!$l(z)||Pl(z)!==null));
return q(r)
}
if(im.match(r)){
u=q(r);
if(c){
v=r.payload;
let deletes=v.deletes,updates=v.updates.filter(([,w])=>dm(w.source));
try{
if(typeof window!=="undefined"&&window.Android){
for(let [rCid,rSumm] of updates){
var isRunning = rSumm && !rSumm.killed && !!rSumm.notFullyIdle && rSumm.status!==K.CascadeRunStatus.IDLE && rSumm.status!==1 && (rSumm.status===K.CascadeRunStatus.RUNNING || rSumm.status===K.CascadeRunStatus.BUSY || rSumm.status===2 || rSumm.status===4);
if(isRunning){
if(!_activeTasks.has(rCid)){
_activeTasks.add(rCid);
window.Android.postNotification("task_progress","Antigravity Task Progress","Running task in "+(rSumm.title||"conversation"),rCid,!0,-1);
}
}else{
_activeTasks.delete(rCid);
try{window.Android&&window.Android.cancelNotification&&window.Android.cancelNotification("cascade_prog_"+rCid,0);}catch(_){}
}
}
for(let delCid of (deletes||[])){
_activeTasks.delete(delCid);
try{window.Android&&window.Android.cancelNotification&&window.Android.cancelNotification("cascade_prog_"+delCid,0);}catch(_){}
}
}
}catch(_){}
n(D7a(b,updates.filter(([,w])=>!$l(w)),deletes));
m(updates.filter(([,w])=>!$l(w)||Pl(w)!==null));
}
return u
}
return q(r)
}
}
};"""
    content = re.sub(pattern, new_g7a, content, count=1, flags=re.DOTALL)

    # Wrap clearNotifications
    old_clear = "async clearNotifications(a){this.extensionApi?"
    new_clear = (
        'async clearNotifications(a){'
        'try{if(typeof window!=="undefined"&&window.Android&&typeof window.Android.cancelNotification==="function"){'
        'window.Android.cancelNotification("cascade_prog_"+a,0);'
        'window.Android.cancelNotification("cascade_done_"+a,0);'
        '}}catch(_){}'
        'this.extensionApi?'
    )
    content = must_replace(content, old_clear, new_clear, "clear_notifications_native_wrap")

    # Mute cascadeDone audio sound file in app setup
    old_sound = 'soundFiles:{cascadeDone:"/antigravityCascadeDone.mp3",actionRequired:"/antigravityActionRequired.mp3",voicePreviews:"/voices"}'
    new_sound = 'soundFiles:{cascadeDone:"",actionRequired:"/antigravityActionRequired.mp3",voicePreviews:"/voices"}'
    content = must_replace(content, old_sound, new_sound, "mute_cascadeDone_sound_file")

    return content


def patch_lexical_punctuation_cursor_fix(content):
    """Fix 5: Lexical cursor jumping before punctuation mark on Android."""
    if "/*__agyPunctuationCursorFixed*/" in content:
        return content

    # 1. Disable postDeleteSelectionToRestore rollback on selection change
    old_rollback = (
        'var m=Ct();if(k.postDeleteSelectionToRestore&&Wt(m)&&m.isCollapsed()){var n=m.anchor,p=k.postDeleteSelectionToRestore.anchor;'
        'if(n.key===p.key&&n.offset===p.offset+1||n.offset===1&&Jt(p).is(Jt(n).getPreviousSibling()))m=k.postDeleteSelectionToRestore.clone(),Dt(m)}k.postDeleteSelectionToRestore=null;if(Wt(m)){'
    )
    new_rollback = (
        '/*__agyPunctuationCursorFixed*/'
        'var m=Ct();k.postDeleteSelectionToRestore=null;if(Wt(m)){'
    )
    content = must_replace(content, old_rollback, new_rollback, "lexical_disable_punctuation_cursor_rollback")

    # 2. Never store postDeleteSelectionToRestore after Android backward delete
    old_store = '(vt(d,\ncs,!0),g=Ct(),Sr&&Wt(g)&&g.isCollapsed()&&(f.postDeleteSelectionToRestore=g,setTimeout(()=>f.postDeleteSelectionToRestore=null)))'
    new_store = '(vt(d,\ncs,!0),g=Ct(),Sr&&Wt(g)&&g.isCollapsed()&&(f.postDeleteSelectionToRestore=null))'
    content = must_replace(content, old_store, new_store, "lexical_disable_postDeleteSelectionToRestore_save")

    return content


def patch_backup_restore(content):
    """Custom user Backup & Restore screen alongside parent repo backup tools."""
    if "BackupRestoreScreen" in content:
        return content

    # 1. Update dPb Map to include "Backup and Restore"
    content = must_replace(
        content,
        '["Provide Feedback","Give Feedback"]',
        '["Provide Feedback","Give Feedback"],["Backup and Restore","Backup and Restore"]',
        "dPb_backup_restore_label"
    )

    # 2. Add to mobile settings screen list in A0b
    content = must_replace(
        content,
        'b=[...c.filter(p=>p!=="Account"),...d,...(b?["Provide Feedback"]:[])];',
        'b=[...c.filter(p=>p!=="Account"),...d,...(b?["Provide Feedback"]:[]),"Backup and Restore"];',
        "A0b_mobile_settings_list"
    )

    # 3. Add to screen resolver
    content = must_replace(
        content,
        'case "Provide Feedback":return E.createElement(cVb,null);',
        'case "Provide Feedback":return E.createElement(cVb,null);case "Backup and Restore":return E.createElement(BackupRestoreScreen,null);',
        "screen_resolver_backup_restore"
    )

    # 4. Add to desktop settings sidebar
    content = must_replace(
        content,
        'onClick:()=>{M(BE("Provide Feedback"))},isActive:N&&c==="Provide Feedback"',
        'onClick:()=>{M(BE("Provide Feedback"))},isActive:N&&c==="Provide Feedback"}),E.createElement(TX,{text:"Backup and Restore",label:ZU("Backup and Restore"),onClick:()=>{M(BE("Backup and Restore"))},isActive:N&&c==="Backup and Restore"',
        "desktop_settings_sidebar_backup_restore"
    )

    # 5. Add to desktop settings screen view container
    content = must_replace(
        content,
        'h&&E.createElement("div",{style:{display:b==="Provide Feedback"?"block":"none"}},E.createElement(cVb,null))',
        'h&&E.createElement("div",{style:{display:b==="Provide Feedback"?"block":"none"}},E.createElement(cVb,null)),E.createElement("div",{style:{display:b==="Backup and Restore"?"block":"none"}},E.createElement(BackupRestoreScreen,null))',
        "desktop_view_container_backup_restore"
    )

    # 6. Inject BackupRestoreScreen component before cVb
    backup_restore_comp = '''var BackupRestoreScreen=()=>{
var [status,setStatus]=(0,E.useState)(null);
var [isProcessing,setIsProcessing]=(0,E.useState)(!1);
var [projects,setProjects]=(0,E.useState)([]);
var [selectedProject,setSelectedProject]=(0,E.useState)("all");
var [skills,setSkills]=(0,E.useState)([]);
var [selectedSkill,setSelectedSkill]=(0,E.useState)("all");
var [conversations,setConversations]=(0,E.useState)([]);
var [showRestartPrompt,setShowRestartPrompt]=(0,E.useState)(!1);
var [restartMessage,setRestartMessage]=(0,E.useState)("");
(0,E.useEffect)(()=>{
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.listProjects==="function"){
var pList=JSON.parse(window.Android.listProjects()||"[]");
if(Array.isArray(pList))setProjects(pList);
}
}catch(_){}
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.listSkills==="function"){
var sList=JSON.parse(window.Android.listSkills()||"[]");
if(Array.isArray(sList))setSkills(sList);
}
}catch(_){}
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.listConversations==="function"){
var cList=JSON.parse(window.Android.listConversations()||"[]");
if(Array.isArray(cList))setConversations(cList);
}
}catch(_){}
if(typeof window!=="undefined"){
window.__onBackupRestoreStatus=function(res){
setIsProcessing(!1);
if(typeof res==="string"){try{res=JSON.parse(res)}catch(_){res={message:res}}}
setStatus(res);
if(res&&res.success&&(res.type==="restore_conversation"||res.type==="restore_projects"||res.type==="restore_skills")){
setRestartMessage(res.type==="restore_conversation"?"Conversations restored successfully. Would you like to restart the app now to reload all conversations?":res.type==="restore_skills"?"Skills restored successfully. Would you like to restart the app now to reload custom skills?":"Projects restored successfully. Would you like to restart the app now to reload your workspace?");
setShowRestartPrompt(!0);
}
};
return function(){
if(typeof window!=="undefined")window.__onBackupRestoreStatus=null;
};
}
},[]);
var onBackupConvos=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to choose backup location..."});
try{
if(window.Android&&typeof window.Android.backupConversations==="function")window.Android.backupConversations();
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onRestoreConvos=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to select conversations backup archive..."});
try{
if(window.Android&&typeof window.Android.restoreConversations==="function")window.Android.restoreConversations();
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onBackupProj=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to choose backup location..."});
try{
if(window.Android&&typeof window.Android.backupProjects==="function")window.Android.backupProjects(selectedProject==="all"?"":selectedProject);
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onRestoreProj=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to select projects backup archive..."});
try{
if(window.Android&&typeof window.Android.restoreProjects==="function")window.Android.restoreProjects(selectedProject==="all"?"":selectedProject);
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onBackupSkills=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to choose backup location..."});
try{
if(window.Android&&typeof window.Android.backupSkills==="function")window.Android.backupSkills(selectedSkill==="all"?"":selectedSkill);
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onRestoreSkills=()=>{
setIsProcessing(!0);
setStatus({type:"info",message:"Opening file picker to select skills backup archive..."});
try{
if(window.Android&&typeof window.Android.restoreSkills==="function")window.Android.restoreSkills(selectedSkill==="all"?"":selectedSkill);
else{setIsProcessing(!1);setStatus({type:"error",message:"Android native bridge unavailable."})}
}catch(err){setIsProcessing(!1);setStatus({type:"error",message:err.message||String(err)})}
};
var onRestartApp=()=>{
try{
if(window.Android&&typeof window.Android.restartApp==="function")window.Android.restartApp();
else window.location.reload();
}catch(_){window.location.reload()}
};

return E.createElement("div",{className:"space-y-6 max-w-2xl pb-10"},
E.createElement("div",{className:"space-y-1.5"},
E.createElement("h2",{className:"text-xl font-bold tracking-tight text-foreground m-0"},"Test Backup and Restore"),
E.createElement("p",{className:"text-sm text-muted-foreground m-0"},"Fast native backup and restore for conversations, projects, and skills.")),
showRestartPrompt&&E.createElement("div",{className:"p-4 rounded-xl border border-primary/30 bg-primary/10 text-primary space-y-3"},
E.createElement("div",{className:"font-medium text-sm leading-relaxed"},restartMessage),
E.createElement("div",{className:"flex gap-2"},
E.createElement("button",{type:"button",onClick:onRestartApp,className:"px-3 py-1.5 rounded-lg text-xs font-semibold bg-primary text-primary-foreground border-none cursor-pointer hover:opacity-90 transition-opacity"},"Restart App Now"),
E.createElement("button",{type:"button",onClick:()=>setShowRestartPrompt(!1),className:"px-3 py-1.5 rounded-lg text-xs font-medium bg-background text-foreground border border-border cursor-pointer hover:bg-muted transition-colors"},"Later"))),
status&&E.createElement("div",{className:"p-3.5 rounded-xl text-sm flex items-start justify-between gap-2.5 transition-all "+(status.type==="error"?"border border-destructive/40 bg-destructive/10 text-destructive":(status.type==="success"||status.success)?"border border-green-500/40 bg-green-500/10 text-green-500":"border border-border bg-sidebar-muted/40 text-muted-foreground")},
E.createElement("div",{className:"flex-1 leading-snug"},status.message||JSON.stringify(status)),
E.createElement("button",{type:"button",onClick:()=>setStatus(null),className:"text-xs opacity-60 hover:opacity-100 p-1 border-none bg-transparent cursor-pointer text-inherit"},"✕")),
E.createElement("div",{className:"rounded-2xl border border-border bg-sidebar-muted/20 p-4 space-y-3.5 shadow-xs"},
E.createElement("div",{className:"flex items-center gap-3"},
E.createElement("div",{className:"p-2.5 rounded-xl bg-primary/10 text-primary flex items-center justify-center"},
E.createElement(rx,{name:"forum",size:22})),
E.createElement("div",null,
E.createElement("h3",{className:"font-semibold text-base text-foreground m-0"},"Conversations & Trajectories"),
E.createElement("p",{className:"text-xs text-muted-foreground mt-0.5 mb-0 leading-relaxed"},
"Fast, compressed archive of conversation history, transcripts, and brain artifacts (.zip). Space-saving and complete."))),
E.createElement("div",{className:"flex flex-wrap gap-2.5 pt-1"},
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onBackupConvos,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-primary text-primary-foreground border-none cursor-pointer flex items-center gap-1.5 shadow-xs hover:opacity-90 disabled:opacity-50"},
E.createElement(rx,{name:"upload",size:16}),"Backup Conversations"),
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onRestoreConvos,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-secondary text-secondary-foreground border border-border cursor-pointer flex items-center gap-1.5 hover:bg-muted disabled:opacity-50"},
E.createElement(rx,{name:"download",size:16}),"Restore Conversations"))),
E.createElement("div",{className:"rounded-2xl border border-border bg-sidebar-muted/20 p-4 space-y-3.5 shadow-xs"},
E.createElement("div",{className:"flex items-center gap-3"},
E.createElement("div",{className:"p-2.5 rounded-xl bg-primary/10 text-primary flex items-center justify-center"},
E.createElement(rx,{name:"folder_zip",size:22})),
E.createElement("div",null,
E.createElement("h3",{className:"font-semibold text-base text-foreground m-0"},"Project Files"),
E.createElement("p",{className:"text-xs text-muted-foreground mt-0.5 mb-0 leading-relaxed"},
"Backup and restore workspace projects as standard ZIP archives."))),
E.createElement("div",{className:"space-y-1.5 pt-1"},
E.createElement("label",{className:"block text-xs font-medium text-muted-foreground"},"Target Project Scope:"),
E.createElement("select",{value:selectedProject,onChange:e=>setSelectedProject(e.target.value),className:"w-full p-2.5 rounded-xl bg-background border border-border text-foreground text-sm focus:outline-none focus:ring-1 focus:ring-primary cursor-pointer"},
E.createElement("option",{value:"all"},"All Scratch Projects (Complete Workspace)"),
projects.map(p=>E.createElement("option",{key:p,value:p},"Project: "+p)))),
E.createElement("div",{className:"flex flex-wrap gap-2.5 pt-1"},
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onBackupProj,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-primary text-primary-foreground border-none cursor-pointer flex items-center gap-1.5 shadow-xs hover:opacity-90 disabled:opacity-50"},
E.createElement(rx,{name:"upload",size:16}),"Backup Projects (.zip)"),
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onRestoreProj,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-secondary text-secondary-foreground border border-border cursor-pointer flex items-center gap-1.5 hover:bg-muted disabled:opacity-50"},
E.createElement(rx,{name:"download",size:16}),"Restore Projects (.zip)"))),
E.createElement("div",{className:"rounded-2xl border border-border bg-sidebar-muted/20 p-4 space-y-3.5 shadow-xs"},
E.createElement("div",{className:"flex items-center gap-3"},
E.createElement("div",{className:"p-2.5 rounded-xl bg-primary/10 text-primary flex items-center justify-center"},
E.createElement(rx,{name:"psychology",size:22})),
E.createElement("div",null,
E.createElement("h3",{className:"font-semibold text-base text-foreground m-0"},"Skills & Runbooks"),
E.createElement("p",{className:"text-xs text-muted-foreground mt-0.5 mb-0 leading-relaxed"},
"Backup and restore custom agent skills, tools, and procedural runbooks as standard ZIP archives."))),
E.createElement("div",{className:"space-y-1.5 pt-1"},
E.createElement("label",{className:"block text-xs font-medium text-muted-foreground"},"Target Skill Scope:"),
E.createElement("select",{value:selectedSkill,onChange:e=>setSelectedSkill(e.target.value),className:"w-full p-2.5 rounded-xl bg-background border border-border text-foreground text-sm focus:outline-none focus:ring-1 focus:ring-primary cursor-pointer"},
E.createElement("option",{value:"all"},"All Skills (Complete Library)"),
skills.map(s=>E.createElement("option",{key:s,value:s},"Skill: "+s)))),
E.createElement("div",{className:"flex flex-wrap gap-2.5 pt-1"},
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onBackupSkills,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-primary text-primary-foreground border-none cursor-pointer flex items-center gap-1.5 shadow-xs hover:opacity-90 disabled:opacity-50"},
E.createElement(rx,{name:"upload",size:16}),"Backup Skills (.zip)"),
E.createElement("button",{type:"button",disabled:isProcessing,onClick:onRestoreSkills,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-secondary text-secondary-foreground border border-border cursor-pointer flex items-center gap-1.5 hover:bg-muted disabled:opacity-50"},
E.createElement(rx,{name:"download",size:16}),"Restore Skills (.zip)")))
);
};
'''
    content = must_replace(content, 'var cVb=E.memo(function(){', backup_restore_comp + 'var cVb=E.memo(function(){', "cVb_inject_BackupRestoreScreen")
    return content


def patch_notification_settings_clean(content):
    """Notification Settings screen for Android native notification channels."""
    if "NotificationSettingsScreen" in content:
        return content

    # 1. Update dPb label map
    old_dpb = '["Provide Feedback","Give Feedback"],["Backup and Restore","Backup and Restore"]'
    new_dpb = '["Provide Feedback","Give Feedback"],["Backup and Restore","Backup and Restore"],["Notifications","Notification Settings"]'
    content = must_replace(content, old_dpb, new_dpb, "dPb_notifications_label")

    # 2. Make Notifications always visible on Android
    old_r0b = 'var r0b=()=>{var a=bk(),b=a.get("notificationsSettings")??!1'
    new_r0b = 'var r0b=()=>{var a=bk(),b=!0'
    content = must_replace(content, old_r0b, new_r0b, "r0b_force_notification_settings_visible")

    # 3. Replace cWb notification settings screen
    notification_settings_comp = """var NotificationSettingsScreen=()=>{
var [coreEnabled,setCoreEnabled]=(0,E.useState)(!0);
var [progressEnabled,setProgressEnabled]=(0,E.useState)(!0);
var [alertsEnabled,setAlertsEnabled]=(0,E.useState)(!0);
var [testStatus,setTestStatus]=(0,E.useState)("");
(0,E.useEffect)(()=>{
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.getNotificationSettings==="function"){
var s=JSON.parse(window.Android.getNotificationSettings()||"{}");
if(s.core_enabled!==void 0)setCoreEnabled(!!s.core_enabled);
if(s.progress_enabled!==void 0)setProgressEnabled(!!s.progress_enabled);
if(s.alerts_enabled!==void 0)setAlertsEnabled(!!s.alerts_enabled);
}
}catch(_){}
},[]);
var onToggleCore=(e)=>{
var v=e.target.checked;
setCoreEnabled(v);
try{window.Android&&window.Android.setNotificationSetting&&window.Android.setNotificationSetting("core_enabled",v)}catch(_){}
};
var onToggleProgress=(e)=>{
var v=e.target.checked;
setProgressEnabled(v);
try{window.Android&&window.Android.setNotificationSetting&&window.Android.setNotificationSetting("progress_enabled",v)}catch(_){}
};
var onToggleAlerts=(e)=>{
var v=e.target.checked;
setAlertsEnabled(v);
try{window.Android&&window.Android.setNotificationSetting&&window.Android.setNotificationSetting("alerts_enabled",v)}catch(_){}
};
var onOpenSystemSettings=()=>{
try{window.Android&&window.Android.openNotificationSettings&&window.Android.openNotificationSettings()}catch(_){}
};

return E.createElement("div",{className:"space-y-6 max-w-2xl pb-10"},
E.createElement("div",{className:"space-y-1.5"},
E.createElement("h2",{className:"text-xl font-bold tracking-tight text-foreground m-0"},"Android System Notifications"),
E.createElement("p",{className:"text-sm text-muted-foreground m-0"},
"Control floating alerts, silent completion banners, and persistent progress notifications.")),
E.createElement("div",{className:"rounded-2xl border border-border bg-sidebar-muted/20 p-4 space-y-4 shadow-xs"},
E.createElement("div",{className:"flex items-center justify-between gap-4"},
E.createElement("div",{className:"space-y-0.5"},
E.createElement("div",{className:"font-semibold text-sm text-foreground"},"Running Agent Task Notifications"),
E.createElement("div",{className:"text-xs text-muted-foreground leading-relaxed"},"Shows ongoing background tasks across all conversations")),
E.createElement("input",{type:"checkbox",checked:progressEnabled,onChange:onToggleProgress,className:"h-4 w-4 rounded accent-primary cursor-pointer"})),
E.createElement("div",{className:"h-px bg-border/60"}),
E.createElement("div",{className:"flex items-center justify-between gap-4"},
E.createElement("div",{className:"space-y-0.5"},
E.createElement("div",{className:"font-semibold text-sm text-foreground"},"Task Alerts & Completion (Silent)"),
E.createElement("div",{className:"text-xs text-muted-foreground leading-relaxed"},"Floating banners when tasks finish or need input. All sounds muted.")),
E.createElement("input",{type:"checkbox",checked:alertsEnabled,onChange:onToggleAlerts,className:"h-4 w-4 rounded accent-primary cursor-pointer"})),
E.createElement("div",{className:"h-px bg-border/60"}),
E.createElement("div",{className:"flex items-center justify-between gap-4"},
E.createElement("div",{className:"space-y-0.5"},
E.createElement("div",{className:"font-semibold text-sm text-foreground"},"Antigravity Core Background Status"),
E.createElement("div",{className:"text-xs text-muted-foreground leading-relaxed"},"Foreground notification keeping the Linux environment and language server alive")),
E.createElement("input",{type:"checkbox",checked:coreEnabled,onChange:onToggleCore,className:"h-4 w-4 rounded accent-primary cursor-pointer"}))),
E.createElement("div",{className:"flex gap-2.5 pt-1"},
E.createElement("button",{type:"button",onClick:onOpenSystemSettings,className:"px-3.5 py-2 rounded-xl text-xs font-semibold bg-secondary text-secondary-foreground border border-border cursor-pointer flex items-center gap-1.5 hover:bg-muted"},
E.createElement(rx,{name:"settings",size:16}),"Open Android Channel Settings"))
);
};
var cWb=()=>E.createElement(NotificationSettingsScreen,null);"""

    old_cwb = 'var cWb=()=>bk().get("notificationsSettings")??!1?E.createElement(YU,{title:"Notifications",description:"Manage your notification preferences."},E.createElement(NV,{screen:"Notifications",renderSection:a=>a.id==="notifications-sound"&&a.settings.length>0?E.createElement(bV,{title:a.title,id:a.id},E.createElement($U,null,a.settings.map(b=>b==="agentSoundVolume"?E.createElement(bWb,{key:b}):E.createElement(MV,{key:b,settingKey:b})))):void 0})):null;'
    content = must_replace(content, old_cwb, notification_settings_comp, "cWb_replace_notification_settings")

    return content


def patch_convo_switcher(content):
    """Deep linking hook window.__agyOpenConversation(cid) and router startup."""
    if "window.__agyOpenConversation=" in content:
        return content

    # 1. Hook SBd and define window.__agyOpenConversation
    old_sbd = 'function SBd(a){o7&&o7.navigate({to:"/c/$cascadeId",params:{cascadeId:a}})}'
    new_sbd = (
        'function SBd(a){if(o7){o7.navigate({to:"/c/$cascadeId",params:{cascadeId:a}})}}'
        'window.__agyOpenConversation=function(a){if(!a)return;var c=String(a).trim();'
        'try{if(typeof window.__agySwitchConversation==="function"){window.__agySwitchConversation(c);}}catch(_){}'
        'try{if(o7){o7.navigate({to:"/c/$cascadeId",params:{cascadeId:c}});}else{window.__agyPendingCascadeId=c;}}catch(_){window.__agyPendingCascadeId=c;}};'
    )
    content = must_replace(content, old_sbd, new_sbd, "sbd_open_conversation_global")

    # 2. Hook router creation to flush pending cascade ID
    old_router = 'o7=p=new IAb({routeTree:OBd,history:q,InnerWrap:k,context:xBd,basepath:p.basepath,parseSearch:QBd,stringifySearch:RBd})'
    new_router = (
        'o7=p=new IAb({routeTree:OBd,history:q,InnerWrap:k,context:xBd,basepath:p.basepath,parseSearch:QBd,stringifySearch:RBd});'
        'try{if(window.__agyPendingCascadeId){'
        'var _pendCid=window.__agyPendingCascadeId;'
        'window.__agyPendingCascadeId=null;'
        'setTimeout(()=>{window.__agyOpenConversation(_pendCid)},50);'
        '}}catch(_){}'
    )
    content = must_replace(content, old_router, new_router, "router_flush_pending_cascade_init")

    # 3. Hook initial memory router path
    old_mem = 'case "memory":q=pyb({initialEntries:[p.historyType.initialPath??"/"]});break b;'
    new_mem = 'case "memory":q=pyb({initialEntries:[((typeof window!=="undefined"&&window.__agyPendingCascadeId)?("/c/"+window.__agyPendingCascadeId):(p.historyType.initialPath??"/"))]});break b;'
    content = must_replace(content, old_mem, new_mem, "router_initial_memory_path_cascade")

    return content


def patch_conversation_search_all(content):
    """Integrates Android native searchConversations bridge, jump-to-message, and in-convo search (v2.40.0)."""
    if "window.__agyOpenInConvoSearch=" in content:
        return content

    # 1. In rad: replace language server search with Android native ConversationSearchHelper
    old_search_call = 'let P=Q(await O(d({query:b,limit:G,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:J.signal})));'
    new_search_call = (
        'let P;'
        'try{'
        'if(typeof window!=="undefined"&&window.Android&&(typeof window.Android.searchConversations==="function"||typeof window.Android.searchAllConversations==="function")){'
        'var _fn=window.Android.searchConversations||window.Android.searchAllConversations;'
        'var _targetCid=(c&&c.targetCascadeId)||"";'
        'var _raw=_fn.call(window.Android,b,_targetCid),_parsed=JSON.parse(_raw||"[]");'
        'P={results:_parsed,indexStale:!1,diskFull:!1}'
        '}else{'
        'P=Q(await O(d({query:b,limit:G,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:J.signal})))'
        '}'
        '}catch(_se){'
        'P=Q(await O(d({query:b,limit:G,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:J.signal})))'
        '}'
    )
    content = must_replace(content, old_search_call, new_search_call, "rad_search_conversations")

    # 2. In pad: unique ID per match occurrence, format label with sender tag and step index
    old_pad = r'function pad(a,b){var c=jad(a.snippetMatchRanges),{snippet:d,matches:f}=kad(a.snippet,c);(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title.trim().toLowerCase().includes(c)&&(d="",f=void 0);return{type:"basic",item:{id:lad(a),label:a.title||"Untitled Conversation"'
    new_pad = (
        'function pad(a,b){var c=jad(a.snippetMatchRanges),{snippet:d,matches:f}=kad(a.snippet,c);'
        r'(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title&&a.title.trim().toLowerCase().includes(c)&&a.matchedStepIndex===void 0&&(d="",f=void 0);'
        'var _senderTag=a.sender==="user"?"[User] ":(a.sender==="agent"?"[Agent] ":"");'
        'var _stepSuffix=a.matchedStepIndex!==void 0?" \u00b7 Step "+a.matchedStepIndex:"";'
        'var _lbl=_senderTag+(a.title||"Untitled Conversation")+_stepSuffix;'
        'var _uid=a.uniqueId||(a.matchedStepIndex!==void 0?(a.cascadeId+":"+a.matchedStepIndex+":"+(a.startOffset||0)):lad(a));'
        'return{type:"basic",item:{id:_uid,cascadeId:a.cascadeId,matchedStepIndex:a.matchedStepIndex,snippet:a.snippet,queryMatches:a.snippetMatchRanges,sender:a.sender,matchText:a.matchText,label:_lbl'
    )
    content = must_replace(content, old_pad, new_pad, "pad_unique_item_and_step_label")

    # 3. In selectOrClose: jump to conversation and step with sender and matchText
    old_select_close = 'selectOrClose:ca=>{ba(ca);if(ca){var da=mad(ca.id,S);f(da??{cascadeId:ca.id})}d()}'
    new_select_close = (
        'selectOrClose:ca=>{ba(ca);if(ca){'
        'var da=mad(ca.id,S);'
        'var _cid=(ca.cascadeId||(da&&da.cascadeId)||ca.id||"").split(":")[0];'
        'var _step=ca.matchedStepIndex!==void 0?ca.matchedStepIndex:(da&&da.matchedStepIndex);'
        'var _snip=ca.snippet||(da&&da.snippet)||"";'
        'var _sender=ca.sender||(da&&da.sender)||"";'
        'var _matchText=ca.matchText||(da&&da.matchText)||(b||"").trim();'
        'window.__agPendingConvoJump={cascadeId:_cid,stepIndex:_step,snippet:_snip,sender:_sender,query:_matchText,time:Date.now()};'
        'typeof window.__agTriggerPendingJump==="function"&&window.__agTriggerPendingJump();'
        'f(da??{cascadeId:_cid})}d()}'
    )
    content = must_replace(content, old_select_close, new_select_close, "selectOrClose_step_jump")

    # 4. In zad filter menu: add "Only This Conversation" toggle
    old_filter_item = 'F.createElement(UK,{checked:d.includes("scheduled"),onCheckedChange:()=>{f("scheduled");k(!1)}},F.createElement("span",{"data-testid":"palette-filter-scheduled"},"Only Automations"))'
    new_filter_item = (
        'F.createElement(UK,{checked:d.includes("scheduled"),onCheckedChange:()=>{f("scheduled");k(!1)}},F.createElement("span",{"data-testid":"palette-filter-scheduled"},"Only Automations")),'
        'F.createElement(UK,{checked:d.includes("current"),onCheckedChange:()=>{f("current");k(!1)}},F.createElement("span",{"data-testid":"palette-filter-current"},"Only This Conversation"))'
    )
    content = must_replace(content, old_filter_item, new_filter_item, "zad_filter_only_current")

    # 5. In rad() call in Conversations palette: pass targetCascadeId when "current" filter active
    old_rad_call = 'rad(E,b,{archivedOnly:v,includeSideQuestions:h,limit:I||G?500:50})'
    new_rad_call = 'rad(E,b,{archivedOnly:v,includeSideQuestions:h,limit:I||G?500:50,targetCascadeId:p.includes("current")?(l.currentCascadeId||""):""})'
    content = must_replace(content, old_rad_call, new_rad_call, "rad_call_target_cascade")

    # 6. Dynamic placeholder
    old_placeholder = 'placeholder:"Search for conversations...",prefix:bV.Conversations,'
    new_placeholder = 'placeholder:p.includes("current")?"Search in this conversation...":"Search for conversations...",prefix:bV.Conversations,'
    content = must_replace(content, old_placeholder, new_placeholder, "convo_search_placeholder")

    # 7. Mobile header in-conversation search button
    old_mobile_hdr = '!c&&F.createElement(F.Fragment,null,F.createElement(v3d,{cascadeId:a}),F.createElement(C2d,null)'
    new_mobile_hdr = (
        '!c&&F.createElement(F.Fragment,null,'
        'F.createElement(DW,{iconName:"search",onClick:()=>{window.__agyOpenInConvoSearch?window.__agyOpenInConvoSearch():(m(Bh.CONVERSATION_PICKER_OPEN,"sidebar_search_button"),l&&l.executeCommand("openConvoPicker"))},"aria-label":"Search in conversation",dataTestId:"mobile-search-in-conversation",size:"icon-touch"}),'
        'F.createElement(v3d,{cascadeId:a}),F.createElement(C2d,null)'
    )
    content = must_replace(content, old_mobile_hdr, new_mobile_hdr, "mobile_header_in_convo_search")

    # 8. 3-dots menu in v3d: add "Search in conversation"
    old_v3d_menu = 'a&&(sa.push({iconName:"edit",tooltip:"Rename",onClick:ba}),'
    new_v3d_menu = (
        'a&&(sa.push({iconName:"search",tooltip:"Search in conversation",onClick:()=>{window.__agyOpenInConvoSearch&&window.__agyOpenInConvoSearch()}}),'
        'sa.push({iconName:"edit",tooltip:"Rename",onClick:ba}),'
    )
    content = must_replace(content, old_v3d_menu, new_v3d_menu, "v3d_menu_in_convo_search")

    # 9. Desktop titlebar: add in-conversation search button
    old_desktop_hdr = 'O&&F.createElement(v3d,{cascadeId:b,paneId:d})'
    new_desktop_hdr = (
        'O&&F.createElement(F.Fragment,null,'
        'F.createElement(DW,{iconName:"search",onClick:()=>{window.__agyOpenInConvoSearch&&window.__agyOpenInConvoSearch()},"aria-label":"Search in conversation",dataTestId:"desktop-search-in-conversation"}),'
        'F.createElement(v3d,{cascadeId:b,paneId:d}))'
    )
    if content.count(old_desktop_hdr) == 2:
        content = content.replace(old_desktop_hdr, new_desktop_hdr)
        print("  [OK] desktop_header_in_convo_search (2 sites)")
    else:
        content = must_replace(content, old_desktop_hdr, new_desktop_hdr, "desktop_header_in_convo_search")

    # 10. In Ivd: add data-step-index to user message row
    old_ivd = 'var Ivd=({userStep:a,userStepIndex:b,sendError:c,stackPosition:d})=>{var f=UM();return F.createElement("div",{className:"flex w-full flex-row"},'
    new_ivd = 'var Ivd=({userStep:a,userStepIndex:b,sendError:c,stackPosition:d})=>{var f=UM();return F.createElement("div",{className:"flex w-full flex-row","data-step-index":b},'
    content = must_replace(content, old_ivd, new_ivd, "ivd_user_step_index_attr")

    # 11. Inject window.__agTriggerPendingJump and window.__agyOpenInConvoSearch
    jump_helper = (
        'typeof window!=="undefined"&&!window.__agJumpInjected&&(window.__agJumpInjected=!0,'
        'window.__agTriggerPendingJump=function(){'
        'var tries=0,timer=setInterval(function(){'
        'tries++;'
        'var jump=window.__agPendingConvoJump;'
        'if(!jump||Date.now()-jump.time>15000||tries>50){clearInterval(timer);return;}'
        'var convoView=document.querySelector(\'[data-testid="conversation-view"]\');'
        'if(!convoView)return;'
        'var curCascade=convoView.getAttribute("data-cascade-id");'
        'if(curCascade&&jump.cascadeId&&curCascade!==jump.cascadeId&&curCascade!=="conversation")return;'
        'var q=(jump.query||"").trim().toLowerCase();'
        r'var snipClean=(jump.snippet||"").replace(/^[.\s…]+|[.\s…]+$/g,"").trim().toLowerCase();'
        r'var words=snipClean.split(/\s+/).filter(function(w){return w.length>2&&!w.startsWith("<")&&!w.endsWith(">")}).slice(0,5);'
        'var candidateEls=Array.from(convoView.querySelectorAll('
        '\'[data-testid="user-message"],[data-testid="user-message-bubble"],[data-testid="agent-response"],[data-bubble-side="agent"]\''
        '));'
        'var bestEl=null,bestScore=0;'
        'for(var i=0;i<candidateEls.length;i++){'
        'var cEl=candidateEls[i];'
        'var cText=(cEl.textContent||"").toLowerCase();'
        'var score=0;'
        'if(jump.sender==="user"&&(cEl.getAttribute("data-testid")==="user-message"||cEl.getAttribute("data-testid")==="user-message-bubble"))score+=10;'
        'if(jump.sender==="agent"&&(cEl.getAttribute("data-bubble-side")==="agent"||cEl.getAttribute("data-testid")==="agent-response"))score+=10;'
        'if(q.length>0&&cText.includes(q))score+=25;'
        'if(snipClean.length>5&&cText.includes(snipClean))score+=40;'
        'for(var j=0;j<words.length;j++){if(cText.includes(words[j]))score+=5;}'
        'if(score>bestScore){bestScore=score;bestEl=cEl;}'
        '}'
        'if(!bestEl||bestScore<15){'
        'var walker=document.createTreeWalker(convoView,NodeFilter.SHOW_TEXT);'
        'var n;'
        'while(n=walker.nextNode()){'
        'var t=(n.textContent||"").toLowerCase();'
        'if((q.length>0&&t.includes(q))||(words.length>0&&words.every(function(w){return t.includes(w)}))){'
        'bestEl=n.parentElement;break;'
        '}'
        '}'
        '}'
        'if(bestEl){'
        'clearInterval(timer);'
        'window.__agPendingConvoJump=null;'
        'var target=bestEl.closest(\'[data-bubble-side="agent"],[data-testid="user-message"],[data-testid="agent-response"],[data-turn-content],.message-row\')||bestEl;'
        'for(var p=target;p&&p!==convoView;p=p.parentElement){'
        'if(p.tagName&&p.tagName.toLowerCase()==="details")p.open=!0;'
        '}'
        'target.scrollIntoView({behavior:"smooth",block:"center"});'
        'var origBg=target.style.backgroundColor,origTr=target.style.transition,origOut=target.style.outline,origBs=target.style.boxShadow;'
        'target.style.transition="all 250ms ease";'
        'target.style.backgroundColor="rgba(255, 235, 59, 0.45)";'
        'target.style.outline="2px solid #f59e0b";'
        'target.style.boxShadow="0 0 20px rgba(245, 158, 11, 0.55)";'
        'target.style.borderRadius="10px";'
        'setTimeout(function(){'
        'target.style.backgroundColor="rgba(255, 235, 59, 0.2)";'
        'setTimeout(function(){'
        'target.style.backgroundColor=origBg;'
        'target.style.outline=origOut;'
        'target.style.boxShadow=origBs;'
        'setTimeout(function(){target.style.transition=origTr;},300);'
        '},1500);'
        '},500);'
        '}'
        '},80);'
        '},'
        'window.__agyOpenInConvoSearch=function(){'
        'var existing=document.getElementById("agy-in-convo-hud");'
        'if(existing){existing.querySelector("input")?.focus();return;}'
        'var convoView=document.querySelector(\'[data-testid="conversation-view"]\');'
        'if(!convoView)return;'
        'var hud=document.createElement("div");'
        'hud.id="agy-in-convo-hud";'
        'hud.style.cssText="position:fixed;top:calc(48px + env(safe-area-inset-top, 0px));left:0;right:0;z-index:9999;display:flex;align-items:center;gap:8px;background:rgba(24,24,27,0.98);backdrop-filter:blur(12px);border-bottom:1px solid rgba(255,255,255,0.18);padding:8px 12px;box-shadow:0 8px 24px rgba(0,0,0,0.5);color:#fff;font-family:system-ui,-apple-system,sans-serif;box-sizing:border-box;";'
        'hud.innerHTML=\'<span style="font-size:16px;opacity:0.8;display:flex;align-items:center;">&#x1F50D;</span><input id="agy-in-convo-input" type="search" placeholder="Search in this conversation..." style="flex:1;min-width:0;background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.22);border-radius:18px;padding:6px 12px;outline:none;color:#fff;font-size:14px;"/><span id="agy-in-convo-count" style="font-size:12px;opacity:0.75;white-space:nowrap;min-width:36px;text-align:center;">0/0</span><button id="agy-in-convo-prev" style="background:rgba(255,255,255,0.12);border:none;border-radius:50%;width:30px;height:30px;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:12px;" aria-label="Previous match">&#x25B2;</button><button id="agy-in-convo-next" style="background:rgba(255,255,255,0.12);border:none;border-radius:50%;width:30px;height:30px;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:12px;" aria-label="Next match">&#x25BC;</button><button id="agy-in-convo-close" style="background:none;border:none;color:rgba(255,255,255,0.8);cursor:pointer;padding:6px;font-size:18px;line-height:1;display:flex;align-items:center;" aria-label="Close search">&#x2715;</button>\';'
        'document.body.appendChild(hud);'
        'var matches=[],matchIdx=-1;'
        'var input=hud.querySelector("#agy-in-convo-input");'
        'var countEl=hud.querySelector("#agy-in-convo-count");'
        'function clearHighlights(){'
        'var hl=convoView.querySelectorAll(".agy-search-match");'
        'hl.forEach(function(m){var p=m.parentNode;if(p){p.replaceChild(document.createTextNode(m.textContent),m);p.normalize();}});'
        'matches=[];matchIdx=-1;'
        'if(countEl)countEl.textContent="0/0";'
        '}'
        'function doSearch(val){'
        'clearHighlights();'
        'var q=(val||"").trim();'
        'if(q.length<1)return;'
        'var qLower=q.toLowerCase();'
        'var candidateEls=convoView.querySelectorAll(\'[data-bubble-side="agent"],[data-testid="user-message"],[data-testid="agent-response"]\');'
        'candidateEls.forEach(function(el){'
        'var walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);'
        'var nodes=[],n;'
        'while(n=walker.nextNode()){if(n.textContent.toLowerCase().includes(qLower))nodes.push(n);}'
        'nodes.forEach(function(tNode){'
        'var text=tNode.textContent,lower=text.toLowerCase(),i=0,newFragment=document.createDocumentFragment();'
        'while(true){'
        'var at=lower.indexOf(qLower,i);'
        'if(at===-1){newFragment.appendChild(document.createTextNode(text.substring(i)));break;}'
        'if(at>i)newFragment.appendChild(document.createTextNode(text.substring(i,at)));'
        'var mark=document.createElement("mark");'
        'mark.className="agy-search-match";'
        'mark.style.cssText="background:rgba(255,235,59,0.45);color:inherit;border-radius:2px;padding:0 1px;";'
        'mark.textContent=text.substring(at,at+q.length);'
        'newFragment.appendChild(mark);'
        'matches.push(mark);'
        'i=at+q.length;'
        '}'
        'if(tNode.parentNode)tNode.parentNode.replaceChild(newFragment,tNode);'
        '});'
        '});'
        'if(matches.length>0){matchIdx=0;goToMatch(0);}'
        'else countEl.textContent="0/0";'
        '}'
        'function goToMatch(idx){'
        'if(matches.length===0)return;'
        'matchIdx=(idx+matches.length)%matches.length;'
        'matches.forEach(function(m,i){'
        'if(i===matchIdx){m.style.background="rgba(255,170,0,0.9)";m.style.outline="2px solid #f59e0b";m.scrollIntoView({behavior:"smooth",block:"center"});}'
        'else{m.style.background="rgba(255,235,59,0.45)";m.style.outline="none";}'
        '});'
        'countEl.textContent=(matchIdx+1)+"/"+matches.length;'
        '}'
        'input.addEventListener("input",function(){doSearch(input.value);});'
        'input.addEventListener("keydown",function(e){'
        'if(e.key==="Enter"){e.preventDefault();if(e.shiftKey)goToMatch(matchIdx-1);else goToMatch(matchIdx+1);}'
        'else if(e.key==="Escape"){e.preventDefault();window.__agyCloseInConvoSearch();}'
        '});'
        'hud.querySelector("#agy-in-convo-prev").addEventListener("click",function(){goToMatch(matchIdx-1);});'
        'hud.querySelector("#agy-in-convo-next").addEventListener("click",function(){goToMatch(matchIdx+1);});'
        'hud.querySelector("#agy-in-convo-close").addEventListener("click",function(){window.__agyCloseInConvoSearch();});'
        'input.focus();'
        '},'
        'window.__agyCloseInConvoSearch=function(){'
        'var hud=document.getElementById("agy-in-convo-hud");'
        'if(hud)hud.remove();'
        'var convoView=document.querySelector(\'[data-testid="conversation-view"]\');'
        'if(convoView){'
        'convoView.querySelectorAll(".agy-search-match").forEach(function(m){'
        'var p=m.parentNode;if(p){p.replaceChild(document.createTextNode(m.textContent),m);p.normalize();}'
        '});'
        '}'
        '},'
        'typeof document!=="undefined"&&document.addEventListener("keydown",function(e){'
        'if((e.ctrlKey||e.metaKey)&&(e.key==="f"||e.key==="F")){'
        'var activeTag=(document.activeElement&&document.activeElement.tagName||"").toLowerCase();'
        'if(activeTag!=="textarea"&&!document.activeElement.isContentEditable){'
        'e.preventDefault();window.__agyOpenInConvoSearch();'
        '}'
        '}'
        '},!0));'
    )
    content = jump_helper + content

    return content



def patch_auto_retry_on_internet(content):
    """Auto-retry failed requests/turns when internet reconnects."""
    net_hook = '/* AGY AutoRetry Hook */'
    if net_hook not in content:
        listener = (
            ';/* AGY AutoRetry Hook */(function(){try{if(typeof window!=="undefined"&&!window.__agyAutoRetryInstalled){'
            'window.__agyAutoRetryInstalled=!0;'
            'var triggerRetry=function(){'
            'setTimeout(function(){'
            'if(typeof window.__agyPendingRetry==="function"){'
            'try{window.__agyPendingRetry();window.__agyPendingRetry=null;return;}catch(_){}'
            '}'
            'try{'
            'var btns=document.querySelectorAll("button");'
            'for(var i=0;i<btns.length;i++){'
            'var txt=(btns[i].textContent||"").trim();'
            'if(txt==="Retry"||txt==="Try again"){'
            'btns[i].click();break;'
            '}'
            '}'
            '}catch(_){}'
            '},500);'
            '};'
            'window.addEventListener("online",triggerRetry);'
            'window.addEventListener("agy:network-online",triggerRetry);'
            '}}catch(_){}})();'
        )
        content = content + listener
        print("  [OK] auto_retry_network_listener")
    return content


def patch_lexical_android_select_delete(content):
    """Exposes window.__agySelectAllInEditor for full range select on Android."""
    if "window.__agySelectAllInEditor=" in content:
        return content

    old_target = 'function QSb(a){Sy(()=>At(PSb(a),mSb(a)),[a])};'
    new_target = (
        'function QSb(a){Sy(()=>At(PSb(a),mSb(a)),[a])};'
        'if(typeof window!=="undefined")window.__agySelectAllInEditor=function(){try{'
        'var el=document.activeElement;'
        'var ed=el&&(el.__lexicalEditor||(el.closest&&el.closest(\'[contenteditable="true"]\')&&el.closest(\'[contenteditable="true"]\').__lexicalEditor));'
        'if(!ed){var bx=document.getElementById("antigravity.agentSidePanelInputBox");var ce=bx&&bx.querySelector(\'[contenteditable="true"]\');ed=ce&&ce.__lexicalEditor;}'
        'if(!ed)return!1;'
        'ed.update(function(){var r=yt();r.select(0,Ms(r));},{discrete:!0});'
        'return!0;}catch(_){return!1;}};'
    )
    if old_target in content:
        content = must_replace(content, old_target, new_target, "lexical_expose_select_all_helper_v240")
    return content


def apply_application_tab_patch(content):
    content = must_replace(
        content,
        'Shortcuts:X$,App:{feature:{visible:!1},applyFirst:[{runtimeGating:{host:[Xj.Electron,Xj.Web.Desktop.RemoteControl,Xj.Web.Mobile.RemoteControl]},feature:{visible:!0}}],important:[W$]}}',
        'Shortcuts:X$,App:{feature:{visible:!0}}}',
        "App_visible_feature",
    )
    content = must_replace(
        content,
        'pTe={App:{feature:{visible:!1}}}',
        'pTe={App:{feature:{visible:!0}}}',
        "pTe_App_visible",
    )
    content = must_replace(
        content,
        'return F.createElement(MT,{title:"Application",description:"Manage "+c+" app settings."},F.createElement(lU,{screen:"App"})',
        'return F.createElement(MT,{title:"Application",description:"Manage "+c+" app settings."},F.createElement("div",{id:"agy-application-settings-anchor",className:"flex flex-col gap-8 w-full"}),F.createElement(lU,{screen:"App"})',
        "application_settings_anchor",
    )
    content = must_replace(
        content,
        'var Kvc=({title:a})=>{var b=Jd().core.notificationService,c=(0,F.useCallback)(async()=>{var d=e,f=e;try{f(await d(b.openPreferences()))}finally{d()}},[b]);',
        'var Kvc=({title:a})=>{var b=Jd().core.notificationService,c=(0,F.useCallback)(async()=>{try{if(window.Android&&typeof window.Android.openAppSettings==="function"){window.Android.openAppSettings();return}}catch(_e){}var d=e,f=e;try{f(await d(b.openPreferences()))}finally{d()}},[b]);',
        "app_notifications_android_settings",
    )
    return content


def apply_android_sandbox_capability_patch(content):
    return must_replace(
        content,
        "aKa=()=>Roa()?!1:ht()||XJa()||ZJa()",
        'aKa=()=>Roa()||typeof window!=="undefined"&&window.Android||typeof navigator!=="undefined"&&navigator.userAgent.toLowerCase().includes("android")?!1:ht()||XJa()||ZJa()',
        "aKa_android_sandbox_unsupported",
    )


def apply_lexical_composer_bidi_patch(content):
    return must_replace(
        content,
        "[&_p]:[unicode-bidi:plaintext] [&_li]:[unicode-bidi:plaintext]",
        "agy-lexical-composer",
        "lexical_composer_bidi_isolate",
    )


def apply_gemini_api_key_patch(content):
    content = must_replace(
        content,
        'geminiApiKeys:{feature:{enabled:!1},applyAll:[{runtimeGating:{host:[Xj.Electron]},feature:{enabled:!0}}],important:[{runtimeGating:{customFlag:"cli-hosted-session"},feature:null}]}',
        'geminiApiKeys:{feature:{enabled:!0},important:[{runtimeGating:{customFlag:"cli-hosted-session"},feature:null}]}',
        "geminiApiKeys_enabled",
    )
    content = must_replace(
        content,
        'function Yyc({isActive:a,flushDraftRef:b}){var c=oo(),d=AD(),{logEvent:f}=EJ(),g=BJ().product.nameShort,h=pl().get("electronNativeFeature")?.relaunchApp,',
        'function Yyc({isActive:a,flushDraftRef:b}){var c=oo(),d=AD(),{logEvent:f}=EJ(),g=BJ().product.nameShort,h=pl().get("electronNativeFeature")?.relaunchApp??(typeof window!=="undefined"&&window.Android&&typeof window.Android.relaunchApp==="function"?()=>Promise.resolve(window.Android.relaunchApp()):void 0),',
        "Yyc_android_relaunchApp",
    )
    return content


def apply_plugin_oauth_and_pdf_patch(content):
    content = must_replace(
        content,
        'function GTe(a){bn(window,a,"_blank","noopener,noreferrer")}',
        'function GTe(a){try{if(typeof a==="string"&&/^https?:\\/\\//i.test(a)&&typeof window!=="undefined"&&window.Android&&typeof window.Android.openUrl==="function"){window.Android.openUrl(a);return}}catch(_e){}bn(window,a,"_blank","noopener,noreferrer")}',
        "GTe_android_openUrl",
    )
    content = must_replace(
        content,
        'function op(a){typeof window!=="undefined"&&bn(window,a,"_blank","noopener,noreferrer")}',
        'function op(a){if(typeof window!=="undefined"){try{if(typeof a==="string"&&/^https?:\\/\\//i.test(a)&&window.Android&&typeof window.Android.openUrl==="function"){window.Android.openUrl(a);return}}catch(_e){}bn(window,a,"_blank","noopener,noreferrer")}}',
        "op_android_openUrl",
    )
    content = must_replace(
        content,
        'function rFc(a){a=a?.host;return a!==void 0&&(Zj(Xj.Web,a)||Zj(Xj.Extension.Cider,a))?2:1}',
        'function rFc(a){if(typeof window!=="undefined"&&window.Android)return 1;a=a?.host;return a!==void 0&&(Zj(Xj.Web,a)||Zj(Xj.Extension.Cider,a))?2:1}',
        "rFc_android_local_oauth_redirect",
    )
    content = must_replace(
        content,
        "function KNe({viewerRef:a,state:b,defaultFitMode:c,documentKey:d,setActiveFitMode:f,setIsInitialFitPending:g}){var h=(0,F.useRef)(null);(0,F.useEffect)(()=>{var k=",
        "function KNe({viewerRef:a,state:b,defaultFitMode:c,documentKey:d,setActiveFitMode:f,setIsInitialFitPending:g}){var h=(0,F.useRef)(null);(0,F.useEffect)(()=>{if(b?.error){g(!1);return}var k=",
        "KNe_pdf_error_unmask",
    )
    return content


def patch_main(file_path):
    if not os.path.isfile(file_path):
        print(f"[web-patch-2.40.0] file not found: {file_path}", file=sys.stderr)
        return False

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    _v240_base_applied = (
        "Android.getTheme" in content
        and "__agMpSmartV3" in content
        and "__AgRootEB" in content
        and "agy-application-settings-anchor" in content
        and "F.createElement(C2d,null),r!==void 0" in content
        and 'userAgent.toLowerCase().includes("android")?!1:ht()' in content
        and 'case "Automations":return F.createElement(oke,null);' in content
        and 'F.createElement("div",{style:{display:c==="Automations"?"block":"none",paddingRight:"2.5rem"}},F.createElement(oke,null))' in content
        and "agy-lexical-composer" in content
        and 'geminiApiKeys:{feature:{enabled:!0}' in content
        and "window.Android.relaunchApp" in content
        and "window.Android.openUrl" in content
        and "if(b?.error){g(!1);return}" in content
    )
    if _v240_base_applied and "window.__agyOpenInConvoSearch=" in content and "/*__agyOnlineBannerFix*/" in content and "window.__agySelectAllInEditor=" in content
        and "/* AGY AutoRetry Hook */" in content:
        print("[web-patch-2.40.0] main.js already patched (v2.40.0 + Search + OnlineBanner + SelectAll)")
        return True

    if not _v240_base_applied:
        content = must_replace(
            content,
            'function E_(){return typeof window!=="undefined"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}',
            'function E_(){try{if(typeof window!=="undefined"&&window.Android&&typeof window.Android.getTheme==="function"){var _t=window.Android.getTheme();if(_t==="dark")return!0;if(_t==="light")return!1}if(typeof window!=="undefined"&&window.__AG_RESOLVED_THEME__){if(window.__AG_RESOLVED_THEME__==="dark")return!0;if(window.__AG_RESOLVED_THEME__==="light")return!1}}catch(_e){}return typeof window!=="undefined"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}',
            "E__system_theme",
        )

        # 1b. lHe(a) hostTheme=system resolver + unconditional startup call
        content = must_replace(
            content,
            'function lHe(a){if(typeof window!=="undefined"){var b=(new URLSearchParams(window.location.search)).get("hostTheme");b!=="dark"&&b!=="light"||vj.setState(b);',
            'function lHe(a){if(typeof window!=="undefined"){var b=(new URLSearchParams(window.location.search)).get("hostTheme");b==="system"&&(b=typeof window!=="undefined"&&window.Android&&window.Android.getTheme?window.Android.getTheme():(typeof window!=="undefined"?window.__AG_RESOLVED_THEME__:void 0));b!=="dark"&&b!=="light"||vj.setState(b);',
            "lHe_hostTheme",
        )
        content = must_replace(
            content,
            "f&&lHe(g?.router);",
            "lHe(g?.router);",
            "lHe_startup_call",
        )

        # 1c. Theme sync (window.Android.setTheme, __agOnSystemThemeChanged, setThemeByUser)
        content = must_replace(
            content,
            'C=I=>{m.setState(I);I=F_({hostTheme:b?vj.getState():void 0,themeMode:I});var K=u.getState();K=I===2?K.light:K.dark;var J=G_(I);D=!0;try{y_(J,K,I,b)}finally{D=!1}l.setState(J);B(J)}',
            'C=I=>{m.setState(I);var _origI=I;I=F_({hostTheme:b?vj.getState():void 0,themeMode:I});var K=u.getState();K=I===2?K.light:K.dark;var J=G_(I);D=!0;try{y_(J,K,I,b)}finally{D=!1}l.setState(J);try{var _m=J.uiTheme==="vs-dark"?"dark":"light",_thm=b||_origI!==1?_m:"system";window.__agSelectedTheme=_thm;window.Android&&window.Android.setTheme&&window.Android.setTheme(_thm)}catch(_e){}B(J)}',
            "theme_setTheme",
        )
        content = must_replace(
            content,
            ':window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",\n()=>{m.getState()===1&&C(1)});',
            ':(c=()=>{if(c._updating)return;c._updating=!0;try{var _cur=window.Android&&window.Android.getTheme?window.Android.getTheme():window.__AG_RESOLVED_THEME__;if((_cur==="dark"||_cur==="light")&&vj.getState()!==_cur)vj.setState(_cur)}catch(_e){}try{m.getState()===1&&C(1)}catch(_e){}try{typeof window!=="undefined"&&window.dispatchEvent(typeof CustomEvent==="function"?new CustomEvent("__ag_theme_change"):new Event("__ag_theme_change"))}catch(_e){}c._updating=!1},c._updating=!1,window.__agOnSystemThemeChanged=c,vj.onDidChange(()=>{c._updating||c()}),window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",c));',
            "theme_system_listener",
        )
        content = must_replace(
            content,
            "pushUpdate:I=>{switch(I){case 2:I=2;break;case 3:I=1;break;case 1:I=3;break;default:I=1}bHe(a,I)}",
            'pushUpdate:I=>{var _orig=I;switch(I){case 2:I=2;break;case 3:I=1;break;case 1:I=3;break;default:I=1}bHe(a,I);C(_orig);try{var _um=_orig===2?"light":(_orig===3?"dark":"system");window.Android&&window.Android.setThemeByUser&&window.Android.setThemeByUser(_um)}catch(_e){}}',
            "theme_pushUpdate",
        )

        # 2. AuxPane v2 redesign + Overview [📄] popover button (C2d) on Mobile & Desktop
        content = must_replace(
            content,
            'auxPaneComponent:{feature:{overviewPanelMode:"outputs"}}',
            'auxPaneComponent:{feature:{overviewPanelMode:"full",redesignEnabled:!0}}',
            "auxPane_outputs_to_full",
        )
        content = must_replace(
            content,
            'F.createElement(v3d,{cascadeId:a}),r!==void 0&&(r.kind!=="customView"||t.length>0)&&F.createElement(DW,{iconName:"dock_to_bottom",onClick:()=>{B()},"aria-label":"Toggle Side Panel",dataTestId:"mobile-toggle-aux-sidebar",size:"icon-touch",showAttentionDot:q})',
            'F.createElement(v3d,{cascadeId:a}),F.createElement(C2d,null),r!==void 0&&(r.kind!=="customView"||t.length>0)&&F.createElement(DW,{iconName:"dock_to_bottom",onClick:()=>{B()},"aria-label":"Toggle Side Panel",dataTestId:"mobile-toggle-aux-sidebar",size:"icon-touch",showAttentionDot:q})',
            "mobile_header_C2d",
        )
        content = must_replace(
            content,
            'q=r?F.createElement(wge,{content:V,sidePanel:Y,statusBar:U}):F.createElement(phe,',
            'q=r?F.createElement(wge,{content:X,sidePanel:Y,statusBar:U}):F.createElement(phe,',
            "mobile_wge_with_overview_host",
        )
        content = must_replace(
            content,
            'function w_d(a,b){a=b??a;',
            'function w_d(a,b){a=a??b;',
            "w_d_keep_open_when_count_positive",
        )
        content = must_replace(
            content,
            '{id:"modifiedFiles",get title(){return g5("modifiedFiles")},defaultEnabled:!1}',
            '{id:"modifiedFiles",get title(){return g5("modifiedFiles")},defaultEnabled:!0}',
            "enable_modifiedFiles_by_default",
        )
        content = must_replace(
            content,
            '{type:"fileView",id:"open-file",get title(){return"Open File"},icon:F.createElement(Px,{name:"draft",size:16}),veKey:"v31",onSelect:({logEvent:a,\ncommandsService:b})=>{a("aux_new_tab_open_file_click");b?.executeCommand("openCommandPalette")}}',
            '{type:"fileView",id:"open-file",get title(){return"Open File"},icon:F.createElement(Px,{name:"draft",size:16}),veKey:"v31",onSelect:({logEvent:a,openSidePanelTab:b,panelScope:c})=>\n{a("aux_new_tab_open_file_click");b({type:"fileView",fileView:{}},void 0,{panelScope:c,keepOpen:!0,source:"new_tab_card"})}}',
            "open_file_card",
        )
        content = must_replace(
            content,
            'fileExplorerTab:{feature:{isEnabled:!1},',
            'fileExplorerTab:{feature:{isEnabled:!0},',
            "fileExplorerTab_main",
        )

        # 3. Enable Plugins/Marketplace V3 & Automations and wire them inside Settings (⚙️)
        content = must_replace(
            content,
            'plugins:{feature:!1,applyAll:[{runtimeGating:{customFlag:"enable-plugins"},feature:!0}]}',
            'plugins:{feature:!0,applyAll:[{runtimeGating:{customFlag:"enable-plugins"},feature:!0}]}',
            "plugins_feature",
        )
        content = must_replace(
            content,
            'y=sj(b.getExperimentEnabledProvider("enable-sidecars"),D=>l&&(m||D));',
            'y=uj(!0);',
            "extensibility_y",
        )
        content = must_replace(
            content,
            'showUISidecars:b.getExperimentEnabledProvider("enable-ui-sidecars"),showDeclaredPermissions:b.getExperimentEnabledProvider("jetski-sidecar-declared-permissions"),',
            'showUISidecars:uj(!0),showDeclaredPermissions:b.getExperimentEnabledProvider("jetski-sidecar-declared-permissions"),',
            "extensibility_flags",
        )
        content = must_replace(
            content,
            'deletePlugin:async u=>g(async x=>{var y=zc(rha);y.pluginId=u.pluginId;return x.deletePlugin(y)}),listPluginAuthProviders:async u=>g(x=>x.listPluginAuthProviders(zc(sha,u??{}))),',
            'deletePlugin:async u=>{try{var _dr=await g(async x=>{var y=zc(rha);y.pluginId=u.pluginId;return x.deletePlugin(y)});if(_dr&&_dr.success!==!1)return _dr}catch(_e){}try{if(window.Android&&window.Android.uninstallMarketplacePlugin&&window.Android.uninstallMarketplacePlugin(u.pluginId)){await new Promise(r=>setTimeout(r,250));return{success:!0,message:""}}}catch(_e2){}return{success:!1,message:"Failed to delete plugin"}},listPluginAuthProviders:async u=>{try{return await g(x=>x.listPluginAuthProviders(zc(sha,u??{})))}catch(_e){return{providers:[]}}},',
            "deletePlugin_and_authProviders_fallback",
        )
        content = must_replace(
            content,
            'searchMarketplace:async u=>g(x=>x.searchMarketplace(zc(Eha,{query:u.query??"",groupId:u.groupId??"",pageToken:u.pageToken??""}))),getMarketplaceCustomization:async u=>g(x=>x.getMarketplaceCustomization(zc(Hha,{id:u.id,includePreview:u.includePreview??!1}))),getMarketplaceBundles:async u=>g(x=>x.getMarketplaceBundles(zc(Dha,{ids:u.ids??[]}))),getMarketplaceFeatured:async()=>\ng(u=>u.getMarketplaceFeatured(zc(Fha,{}))),getOnboardingPersonas:async()=>g(u=>u.getOnboardingPersonas(zc(Gha,{}))),installCustomization:async u=>g(x=>x.installCustomization(zc(Iha,{id:u.id,bundleId:u.bundleId}))),',
            NEW_MP_BLOCK_V3,
            "marketplace_rpcs_v3",
        )
        content = must_replace(
            content,
            'function DV(a,b){return b.find(c=>UCc(c.installedFrom,a))}',
            'function DV(a,b){return b.find(c=>UCc(c.installedFrom,a)||(a?.id&&BV(c)===a.id.split("/").pop()))}',
            "DV_match_by_dir_fallback",
        )
        content = must_replace(
            content,
            '["App",{sections:[{get title(){return"General"},settings:[dk.KEEP_COMPUTER_AWAKE,dk.RUN_IN_BACKGROUND]},{advanced:!0,settings:[dk.AUTO_CHECK_FOR_UPDATES]}]}]]);',
            '["App",{sections:[{get title(){return"General"},settings:[dk.KEEP_COMPUTER_AWAKE,dk.RUN_IN_BACKGROUND]},{advanced:!0,settings:[dk.AUTO_CHECK_FOR_UPDATES]}]}],["Automations",{sections:[]}]]);',
            "V1b_automations_screen",
        )
        content = must_replace(
            content,
            '{screen:"Customizations"},{screen:"Browser"},{screen:"Developer"},{screen:"Running"},{screen:"Jetski Chat"}]',
            '{screen:"Customizations"},{screen:"Automations"},{screen:"Browser"},{screen:"Developer"},{screen:"Running"},{screen:"Jetski Chat"}]',
            "settings_nav_screens",
        )
        content = must_replace(
            content,
            'if(!a)return V1b;var b=new Map(V1b);b.delete("Customizations");return b',
            'return V1b',
            "V1b_keep_customizations",
        )
        content = must_replace(
            content,
            'a.get("plugins")&&(m=m.filter(n=>n!=="Customizations"));return m',
            'return m',
            "keep_customizations_in_settings",
        )
        content = must_replace(
            content,
            'var QFc=()=>{var {authorities:a,selectedAuthority:b,setSelectedAuthority:c,selectedGeminiDir:d,selectedConfigDir:f}=GV(),g=pl().get("projectsCustomizations")?.showHeadCustomizationsInMainScreen??!1,h=(0,F.useMemo)(()=>g?["file:///google/src/files/head/depot/"]:[],[g]);return a.length===0?F.createElement(MT,{title:"Customizations"},F.createElement("div",{className:"flex items-center gap-2 text-muted-foreground"},F.createElement(UD,{size:14,className:"text-muted-foreground"}),"Connecting to language server...")):\nF.createElement(PFc,{key:b,geminiDir:d,configDir:f,workspaceUris:h,tabs:a.map(k=>({id:k.authority,label:k.displayName})),selectedAuthority:b,onSelectAuthority:c})}',
            'var QFc=()=>F.createElement(sK,null,F.createElement(MXc,null,F.createElement(LZd,{embedded:!0})))',
            "QFc_replace_with_marketplace_LZd",
        )
        content = must_replace(
            content,
            'case "Customizations":return F.createElement(QFc,null);',
            'case "Customizations":return F.createElement(QFc,null);case "Automations":return F.createElement(oke,null);',
            "mobile_automations_screen",
        )
        content = must_replace(
            content,
            'F.createElement("div",{style:{display:c==="Customizations"?\n"block":"none"}},F.createElement(QFc,null))',
            'F.createElement("div",{style:{display:c==="Customizations"?\n"block":"none"}},F.createElement(QFc,null)),F.createElement("div",{style:{display:c==="Automations"?"block":"none",paddingRight:"2.5rem"}},F.createElement(oke,null))',
            "desktop_settings_automations_screen",
        )
        content = must_replace(
            content,
            'c({to:"/",search:k=>{k={...k};delete k.cascadeId;delete k.focused;',
            'c({to:"/",search:k=>{k={...k};delete k.cascadeId;delete k.focused;delete k.settingsOpen;delete k.settingsScreen;delete k.settingsProjectId;delete k.settingsSection;',
            "close_settings_on_home_nav",
        )

        # Dual-mode EZd / LZd inside Settings modal and on /customizations route
        old_EZd = (
            'function EZd({tab:a,onSelect:b,disabledReasons:c={}}){var d=F.useId();return F.createElement("nav",{"aria-label":"Customizations views",className:"agy-pill inline-flex items-center h-8 rounded-lg border border-border bg-secondary/20 p-0.5 gap-0.5 select-none","data-testid":"plugins-tabs"},DZd.map(({tab:f,to:g})=>{a:{switch(f){case "browse":var h="Marketplace";break a;case "installed":h="Installed";break a}h=void 0}var k=f===a,l=c[f];return l!==void 0?(g=`${d}-${f}`,F.createElement(F.Fragment,{key:f},\n'
            'F.createElement("button",{type:"button","aria-disabled":"true","aria-label":`${h}, ${l}`,"data-tooltip-id":g,className:lk("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary","text-secondary-foreground","opacity-50 !cursor-not-allowed"),"data-testid":`plugins-tab-${f}`},h),F.createElement(ZG,{id:g,place:"bottom"},l))):F.createElement(co,{key:f,\n'
            'to:g,activeOptions:{exact:!0},"aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:lk("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary",k?"bg-secondary text-foreground":"text-secondary-foreground hover:text-foreground"),"data-testid":`plugins-tab-${f}`},h)}))}'
        )
        new_EZd = (
            'function EZd({tab:a,onSelect:b,disabledReasons:c={},inRoute:inR=!0}){var d=F.useId();return F.createElement("nav",{"aria-label":"Customizations views",className:"agy-pill inline-flex items-center h-8 rounded-lg border border-border bg-secondary/20 p-0.5 gap-0.5 select-none","data-testid":"plugins-tabs"},DZd.map(({tab:f,to:g})=>{var h=f==="browse"?"Marketplace":f==="installed"?"Installed":void 0,k=f===a,l=c[f];if(l!==void 0){g=`${d}-${f}`;return F.createElement(F.Fragment,{key:f},F.createElement("button",{type:"button","aria-disabled":"true","aria-label":`${h}, ${l}`,"data-tooltip-id":g,className:lk("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary","text-secondary-foreground","opacity-50 !cursor-not-allowed"),"data-testid":`plugins-tab-${f}`},h),F.createElement(ZG,{id:g,place:"bottom"},l))}var cls=lk("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary",k?"bg-secondary text-foreground":"text-secondary-foreground hover:text-foreground");return inR?F.createElement(co,{key:f,to:g,activeOptions:{exact:!0},"aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:cls,"data-testid":`plugins-tab-${f}`},h):F.createElement("button",{key:f,type:"button","aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:lk(cls,"border-none bg-transparent"),"data-testid":`plugins-tab-${f}`},h)}))}'
        )
        content = must_replace(content, old_EZd, new_EZd, "EZd_dual_mode")

        old_LZd = (
            'function LZd({MarkdownRenderer:a}={}){W4("v126");var {q:b}=ho({strict:!1}),c=Vn({select:D=>D.location.pathname}),d=pl().get("customizations"),{marketplace:f}=lDd(),{marketplaceDisabled:g}=qK(),h=f.kind!=="open"||c.startsWith("/customizations/installed")?"installed":"browse";c=d?.pluginSources??"local";var k=vZ(),l=c==="remote",[m,n]=(0,F.useState)(()=>b??k.searchQuery),[p,q]=(0,F.useState)(b);p!==b&&(q(b),b!==void 0&&n(b));(0,F.useEffect)(()=>{k.searchQuery=m},[k,m]);d=(d?.rankedMarketplace??!1)&&\n'
            '!l;var [r,t]=(0,F.useState)(()=>k.marketplaceCategory);(0,F.useEffect)(()=>{k.marketplaceCategory=r},[k,r]);c=d?r?.id??"":"";var v=(0,F.useRef)(null),u=(0,F.useCallback)(D=>{t(D);v.current&&(v.current.scrollTop=0)},[]),x=d&&h==="browse",y=F.createElement(CZd,{searchQuery:m,onSearchQueryChange:n,placeholder:"Search customizations...",inputTestId:"customizations-search",chips:x&&r?[{id:"category",label:r.label,removeLabel:"Clear category",onRemove:()=>{u(null)},testId:"marketplace-category-chip"}]:\n'
            '[],onInputClick:()=>{},onClearClick:()=>{}}),{logTabToggle:z,logSearch:A}=I3(),B=o9c(m,800),C=(0,F.useRef)(m);(0,F.useEffect)(()=>{l||B===C.current||(C.current=B)&&A(h,B)},[B,h,l,A]);return F.createElement(KZd,{searchQuery:l?"":m,category:c,onSelectCategory:d?u:void 0,rankedMarketplace:d,enabled:!g&&f.kind!=="hidden"},F.createElement("div",{className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{ref:v,className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},\n'
            'F.createElement("div",{className:"sticky top-0 z-20 bg-background"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 pt-8 pb-4 flex flex-col gap-4"},F.createElement("div",{className:"flex flex-wrap items-center justify-between gap-2 sm:gap-4"},F.createElement("h1",{className:"text-xl font-medium text-foreground select-none sm:px-3 m-0"},"Customizations"),F.createElement("div",{className:"flex items-center gap-4"},f.kind!=="hidden"&&F.createElement(EZd,{tab:h,onSelect:z,disabledReasons:f.kind===\n'
            '"disabled"?{browse:f.reason}:void 0}))),d?F.createElement("div",{className:"flex items-center gap-2"},F.createElement("div",{className:"min-w-0 flex-1"},y),x&&F.createElement(FZd,{category:r,onCategoryChange:u})):y)),F.createElement("div",{className:"max-w-4xl w-full mx-auto px-4 sm:px-8 py-6"},F.createElement(cDd,{value:m},l?F.createElement(HZd,{tab:h,MarkdownRenderer:a}):F.createElement(Yn,null))))))}'
        )
        new_LZd = (
            'function LZd({MarkdownRenderer:a,embedded:emb=!1}={}){W4("v126");var {q:b}=ho({strict:!1}),c=Vn({select:D=>D.location.pathname}),pMid=F.useContext(mxa),inR=!emb&&pMid!==void 0&&c.startsWith("/customizations"),mdR=a||a4,[locTab,setLocTab]=(0,F.useState)("browse"),[det,setDet]=(0,F.useState)(null),d=pl().get("customizations"),{marketplace:f}=lDd(),{marketplaceDisabled:g}=qK(),h=f.kind!=="open"?"installed":inR?(c.startsWith("/customizations/installed")?"installed":"browse"):locTab;c=d?.pluginSources??"local";var k=vZ(),l=c==="remote",[m,n]=(0,F.useState)(()=>b??k.searchQuery),[p,q]=(0,F.useState)(b);p!==b&&(q(b),b!==void 0&&n(b));(0,F.useEffect)(()=>{k.searchQuery=m},[k,m]);'
            '(0,F.useEffect)(()=>{if(!inR){window.__agCustSelect=setDet;window.__agCustTab=setLocTab;return()=>{if(window.__agCustSelect===setDet)window.__agCustSelect=null;if(window.__agCustTab===setLocTab)window.__agCustTab=null}}},[inR]);'
            'd=(d?.rankedMarketplace??!1)&&!l;var [r,t]=(0,F.useState)(()=>k.marketplaceCategory);(0,F.useEffect)(()=>{k.marketplaceCategory=r},[k,r]);c=d?r?.id??"":"";var v=(0,F.useRef)(null),u=(0,F.useCallback)(D=>{t(D);v.current&&(v.current.scrollTop=0)},[]),x=d&&h==="browse",y=F.createElement(CZd,{searchQuery:m,onSearchQueryChange:n,placeholder:"Search customizations...",inputTestId:"customizations-search",chips:x&&r?[{id:"category",label:r.label,removeLabel:"Clear category",onRemove:()=>{u(null)},testId:"marketplace-category-chip"}]:[],onInputClick:()=>{},onClearClick:()=>{}}),{logTabToggle:z,logSearch:A}=I3(),B=o9c(m,800),C=(0,F.useRef)(m);'
            '(0,F.useEffect)(()=>{l||B===C.current||(C.current=B)&&A(h,B)},[B,h,l,A]);var onTab=tb=>{inR||setLocTab(tb);setDet(null);z(tb)};'
            'if(!inR&&det)return F.createElement("div",{"data-agy-embedded-cust":"1",className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 py-4"},F.createElement("button",{type:"button",onClick:()=>setDet(null),className:"mb-4 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground bg-transparent border-none cursor-pointer p-0"},F.createElement(Px,{name:"arrow_back",size:16}),"Customizations"),det.bundleId?F.createElement(yXd,{bundleId:det.bundleId}):F.createElement(tDd,{installDir:det.installDir,catalogId:det.catalogId,onUninstalled:()=>setDet(null),onDisconnected:()=>setDet(null),MarkdownRenderer:mdR}))));'
            'return F.createElement(KZd,{searchQuery:l?"":h==="browse"?m:"",category:c,onSelectCategory:d?u:void 0,rankedMarketplace:d,enabled:!g&&f.kind!=="hidden"},F.createElement("div",{"data-agy-embedded-cust":inR?void 0:"1",className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{ref:v,className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},F.createElement("div",{className:"sticky top-0 z-20 bg-background"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 pt-6 pb-4 flex flex-col gap-4"},F.createElement("div",{className:"flex flex-wrap items-center justify-between gap-2 sm:gap-4"},F.createElement("h1",{className:"text-xl font-medium text-foreground select-none sm:px-3 m-0"},"Customizations"),F.createElement("div",{className:"flex items-center gap-4"},f.kind!=="hidden"&&F.createElement(EZd,{tab:h,onSelect:onTab,disabledReasons:f.kind==="disabled"?{browse:f.reason}:void 0,inRoute:inR}))),d?F.createElement("div",{className:"flex items-center gap-2"},F.createElement("div",{className:"min-w-0 flex-1"},y),x&&F.createElement(FZd,{category:r,onCategoryChange:u})):y)),F.createElement("div",{className:"max-w-4xl w-full mx-auto px-4 sm:px-8 py-6"},F.createElement(cDd,{value:m},l?F.createElement(HZd,{tab:h,MarkdownRenderer:mdR}):inR?F.createElement(Yn,null):(h==="browse"?F.createElement(zZd,{MarkdownRenderer:mdR}):F.createElement(hZd,{MarkdownRenderer:mdR})))))))}'
        )
        content = must_replace(content, old_LZd, new_LZd, "LZd_dual_mode")

        content = must_replace(
            content,
            'g=rm(v=>v.newConvoResourceSelector.selectedEnvironmentByProject),h=c.get("currentWorkspace")?.workspaceUri??void 0,k=a||b?.project?.id;a=(0,F.useMemo)(()=>k?d.getProjectStateProvider(k):void 0,[k,d]);a=um(a);var l=k?g[k]:void 0',
            'g=rm(v=>v.newConvoResourceSelector?.selectedEnvironmentByProject),h=c.get("currentWorkspace")?.workspaceUri??void 0,k=a||b?.project?.id;a=(0,F.useMemo)(()=>k?d.getProjectStateProvider(k):void 0,[k,d]);a=um(a);var l=k&&g?g[k]:void 0',
            "safe_redux_selectedEnvironmentByProject",
        )

        content = must_replace(
            content,
            'return Vn({select:c=>{c=c.matches.find(d=>a.from?a.from===d.routeId:d.id===b);Xn(!((a.shouldThrow??!0)&&!c),`Could not find ${a.from?`an active match from "${a.from}"`:"a nearest match!"}`);if(c!==void 0)return a.select?a.select(c):c},structuralSharing:a.structuralSharing})}',
            'return Vn({select:c=>{c=c.matches.find(d=>a.from?a.from===d.routeId:d.id===b)||c.matches[c.matches.length-1]||{params:{},_strictParams:{},search:{},_strictSearch:{}};if(c!==void 0)return a.select?a.select(c):c},structuralSharing:a.structuralSharing})}',
            "route_match_fallback_outside_outlet",
        )

        content = must_replace(
            content,
            'F.createElement(co,{to:d,params:f,search:g,onClick:m,"aria-label":p,"aria-describedby":B,className:"rounded-sm after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary text-left"}',
            'F.createElement(co,{to:d,params:f,search:g,onClick:ev=>{m?.(ev);if(typeof window!=="undefined"&&window.__agCustSelect&&ev?.currentTarget?.closest?.(\'[data-agy-embedded-cust]\')){ev.preventDefault();window.__agCustSelect({installDir:d==="/customizations/plugins/$pluginId"?f?.pluginId:void 0,catalogId:g?.id||(f?yJ(f):void 0)})}},"aria-label":p,"aria-describedby":B,className:"rounded-sm after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary text-left"}',
            "card_detail_in_settings",
        )

        content = must_replace(
            content,
            'F.createElement(co,{to:"/customizations",search:c?{q:b}:void 0,className:h,"data-testid":"marketplace-invitation"},k)',
            'F.createElement(co,{to:"/customizations",search:c?{q:b}:void 0,onClick:ev=>{if(typeof window!=="undefined"&&window.__agCustTab&&ev?.currentTarget?.closest?.(\'[data-agy-embedded-cust]\')){ev.preventDefault();window.__agCustTab("browse")}},className:h,"data-testid":"marketplace-invitation"},k)',
            "browse_in_settings",
        )

        content = must_replace(
            content,
            'var WZ=()=>{var {getActiveEditor:a}=(0,F.useContext)(lM),{logEvent:b}=EJ(),c=wO();return(0,F.useCallback)((d,f)=>{b("AGENT_MANAGER_HOME");c({project:d,clearProject:f?.clearProject});queueMicrotask(()=>{var g=a();g&&document.hasFocus()&&dz(g)})},[a,b,c])};',
            'var WZ=()=>{var {getActiveEditor:a}=(0,F.useContext)(lM),{logEvent:b}=EJ(),c=wO(),hideS=mo();return(0,F.useCallback)((d,f)=>{hideS?.();b("AGENT_MANAGER_HOME");c({project:d,clearProject:f?.clearProject});queueMicrotask(()=>{var g=a();g&&document.hasFocus()&&dz(g)})},[a,b,c,hideS])};',
            "WZ_close_settings_on_prompt",
        )

        content = must_replace(
            content,
            'X8b=()=>{var a=eo(),b=M8b();return(0,F.useCallback)(c=>{var d=b();a({to:"/sidecars/$sidecarId",params:{sidecarId:c},...(d?{search:d}:{})})},[a,b])}',
            'X8b=()=>{var a=eo(),b=M8b(),hideS=mo();return(0,F.useCallback)(c=>{hideS?.();var d=b();a({to:"/sidecars/$sidecarId",params:{sidecarId:c},...(d?{search:d}:{})})},[a,b,hideS])}',
            "X8b_close_settings",
        )

        content = must_replace(
            content,
            'Z8b=()=>{var a=eo(),b=M8b();return(0,F.useCallback)(c=>{var d=b();a({to:"/sidecars/triggers/$triggerId",params:{triggerId:c},...(d?{search:d}:{})})},[a,b])}',
            'Z8b=()=>{var a=eo(),b=M8b(),hideS=mo();return(0,F.useCallback)(c=>{hideS?.();var d=b();a({to:"/sidecars/triggers/$triggerId",params:{triggerId:c},...(d?{search:d}:{})})},[a,b,hideS])}',
            "Z8b_close_settings",
        )

        content = must_replace(
            content,
            'l=b?ZDe(typeof b==="string"?Cg(b):b):"/";d=async n=>{',
            'l=b?ZDe(typeof b==="string"?Cg(b):b):"/sdcard";d=async n=>{',
            "default_sdcard_path",
        )

        # 4. Enable Voice Mode, Microphone, Permissions Selector, Orchestrator Model Selection, and touch/menu fixes
        content = must_replace(
            content,
            'inputComponent:{feature:{hideAgentSelectorIfEmpty:!1,hideInSubagentConversation:!1,showPermissionsSelector:!1,disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:f,showModelUsage:!0,showModelSelectorUpgradePrompts:!1,enableFileSystemCategoriesInMentions:!1,\nenableGoogleWorkspaceMentions:!1,enableVoiceRelay:!1,enablePasteTextAsSnippet:!1,enableQueuedMessageReordering:!1,enableHelpCommand:!1',
            'inputComponent:{feature:{hideAgentSelectorIfEmpty:!1,hideInSubagentConversation:!1,showPermissionsSelector:!0,disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:!0,showModelUsage:!0,showModelSelectorUpgradePrompts:!1,enableFileSystemCategoriesInMentions:!1,\nenableGoogleWorkspaceMentions:!1,enableVoiceRelay:!0,enablePasteTextAsSnippet:!0,enableQueuedMessageReordering:!1,enableHelpCommand:!1',
            "inputComponent_full",
        )
        content = must_replace(
            content,
            '{runtimeGating:{host:[Xj.Web.Desktop,Xj.Electron],customFlag:"enable-permissions-selector"},feature:{showPermissionsSelector:!0}}',
            '{runtimeGating:{customFlag:"enable-permissions-selector"},feature:{showPermissionsSelector:!0}}',
            "showPermissionsSelector_gating",
        )
        content = must_replace(
            content,
            'inputComponent:{feature:{disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:!1,enableVoiceRelay:!1},\napplyAll:',
            'inputComponent:{feature:{disableInlineCompletion:!0,showInternalModesDropdown:!1,showPermissionsSelector:!0,enableMicrophone:!0,enableVoiceRelay:!0},\napplyAll:',
            "inputComponent_short",
        )
        content = must_replace(
            content,
            'remoteConversationCapabilities:{feature:{fork:!1,conversationMentions:!1,pluginMentions:!1,sideQuestion:!1,subagentMessaging:!1,revealInFileManager:!1,extensions:!1,connectors:!1,terminal:!1,browserSubagent:!1,\nlocalPaths:!1,voice:!1,orchestratorModels:!1,queuedMessageReordering:!1}',
            'remoteConversationCapabilities:{feature:{fork:!1,conversationMentions:!1,pluginMentions:!1,sideQuestion:!1,subagentMessaging:!1,revealInFileManager:!1,extensions:!1,connectors:!1,terminal:!0,browserSubagent:!1,\nlocalPaths:!1,voice:!0,orchestratorModels:!1,queuedMessageReordering:!1}',
            "remoteConversationCapabilities",
        )
        content = must_replace(
            content,
            'Bb=[...(G9()?\n["enable-developer-mode"]:[])',
            'Bb=["enable-voice-relay","enable-voice-remote","enable-permissions-selector","enable-paste-text-as-snippet","jetski-autonomous-mode","enable-orchestrator-model-selection",...(G9()?\n["enable-developer-mode"]:[])',
            "Bb_customFlags",
        )
        content = must_replace(
            content,
            'nA={isAvailable:!1,voiceState:"off",voiceConvId:null,muted:!1,liveLines:kA,speed:1};',
            'nA={isAvailable:!0,voiceState:"off",voiceConvId:null,muted:!1,liveLines:kA,speed:1};',
            "nA_voice_isAvailable",
        )
        content = must_replace(
            content,
            'var p=r.length===0||r.some(t=>t.kind==="audioinput");b(p)}}',
            'var p=r.length===0||r.some(t=>t.kind==="audioinput");b(!0)}}',
            "hasMicrophone_always_true",
        )
        content = must_replace(
            content,
            'enabled:Nk()?a.getExperimentEnabledProvider("enable-remote-control-audio-transcription"):a.getExperimentEnabledProvider("enable-audio-transcription")}',
            'enabled:uj(!0)}',
            "audioTranscription_enabled",
        )
        content = must_replace(
            content,
            'var I=!n&&c;v=(x||v)&&u;u=a&&!c&&!z?.isOn;var K=b??a;a=q==="idle"&&!n&&!D;f=f||l||m||p;l=!!z&&!z.isOn&&\n!f&&!c&&a;',
            'var I=!n&&c;v=!!u;u=a&&!c&&!z?.isOn;var K=b??a;a=q==="idle"&&!D;f=f||l||m||p;l=!!z&&!z.isOn&&\n!f&&!c&&a;',
            "micAndVoice_idle",
        )
        content = must_replace(
            content,
            'wg=vTd({cascadeId:Q,\nplanModel:A?.value,enabled:!za&&Ok&&(ja??CM).voice&&(!Bb||!!Q)})',
            'wg=vTd({cascadeId:Q,\nplanModel:A?.value||1018,enabled:!za&&Ok&&(ja??CM).voice&&(!Bb||!!Q)})',
            "vTd_planModel_fallback",
        )
        content = must_replace(
            content,
            '"shrink-0 whitespace-nowrap @max-[400px]/input-footer:w-7 @max-[400px]/input-footer:pointer-coarse:w-9 @max-[400px]/input-footer:justify-center @max-[400px]/input-footer:!p-1.5",Q&&"!cursor-not-allowed opacity-50 hover:!bg-transparent")},F.createElement(wPd,{preset:c,className:"@max-[400px]/input-footer:!h-4 @max-[400px]/input-footer:!w-4"}),F.createElement("span",{ref:P,className:"@max-[400px]/input-footer:hidden supports-[text-box:trim-both_cap_alphabetic]:[text-box:trim-both_cap_alphabetic] supports-[text-box:trim-both_cap_alphabetic]:my-[max(0px,calc((1lh-1cap)/2))]"},\nC),!Q&&F.createElement(Px,{name:"keyboard_arrow_down",size:14,className:"shrink-0 @max-[400px]/input-footer:hidden"})',
            '"shrink-0 whitespace-nowrap",Q&&"!cursor-not-allowed opacity-50 hover:!bg-transparent")},F.createElement(wPd,{preset:c,className:""}),F.createElement("span",{ref:P,className:"supports-[text-box:trim-both_cap_alphabetic]:[text-box:trim-both_cap_alphabetic] supports-[text-box:trim-both_cap_alphabetic]:my-[max(0px,calc((1lh-1cap)/2))]"},\nC),!Q&&F.createElement(Px,{name:"keyboard_arrow_down",size:14,className:"shrink-0"})',
            "mobilePermissionsBadge",
        )

        # 5. Touch & Marketplace refresh fixes
        content = must_replace(
            content,
            'dd=Fd=>{var Gh=ac.current?.getRootElement(),Ng=Fd.target;!Gh||document.activeElement!==Gh||Gh.contains(Ng)||!hb&&Ng?.closest(\'[aria-haspopup="menu"],[aria-haspopup="true"],[aria-haspopup="listbox"]\')||lc(Ng)||Fd.preventDefault()}',
            'dd=Fd=>{var Gh=ac.current?.getRootElement(),Ng=Fd.target;!Gh||document.activeElement!==Gh||Gh.contains(Ng)||Ng instanceof Element&&Ng.closest(\'button,[role="button"],[aria-haspopup],[data-testid="project-selector-trigger"],[data-testid="model-selector-trigger"]\')||lc(Ng)||Fd.preventDefault()}',
            "pointerdown_allow_menu_triggers",
        )
        content = must_replace(
            content,
            'return{onPointerDown(x){p.current=x.pointerType},\nonMouseDown(x){var y=p.current,z=x.nativeEvent,A=m.select("open");if(!(x.button!==0||d==="click"||fF(y,!0)&&g)){var B=u(A,x.currentTarget,D=>D==="click"||D==="mousedown");A=bF(z);if(Enb(A))v(B,z,A,y);else{var C=x.currentTarget;q.request(()=>{v(B,z,C,y)})}}},onClick(x){if(d!=="mousedown-only"){var y=p.current;if(d==="mousedown"&&y)p.current=void 0;else if(!fF(y,!0)||!g){var z=m.select("open");z=u(z,x.currentTarget,A=>A==="click"||A==="mousedown"||A==="keydown"||A==="keyup");v(z,x.nativeEvent,x.currentTarget,\ny)}}},onKeyDown(){p.current=void 0}}',
            'return{onPointerDown(x){p.current=x.pointerType;p.md=!1},\nonMouseDown(x){var y=p.current,z=x.nativeEvent,A=m.select("open");if(!(x.button!==0||d==="click"||fF(y,!0)&&g)){p.md=!0;var B=u(A,x.currentTarget,D=>D==="click"||D==="mousedown");A=bF(z);if(Enb(A))v(B,z,A,y);else{var C=x.currentTarget;q.request(()=>{v(B,z,C,y)})}}},onClick(x){if(d!=="mousedown-only"){var y=p.current;if(d==="mousedown"&&y&&p.md)p.current=void 0,p.md=!1;else if(p.current=void 0,p.md=!1,!fF(y,!0)||!g){var z=m.select("open");z=u(z,x.currentTarget,A=>A==="click"||A==="mousedown"||A==="keydown"||A==="keyup");v(z,x.nativeEvent,x.currentTarget,\ny)}}},onKeyDown(){p.current=void 0;p.md=!1}}',
            "BaseUI_click_fallback_when_mousedown_prevented",
        )
        content = must_replace(
            content,
            "async function tZ(a){var b=e,c=e;try{a.isStreaming()?c(await b(a.refreshSkills())):c(await b(a.refresh()))}finally{b()}}",
            "async function tZ(a){var b=e,c=e;try{c(await b(a.refresh()))}finally{b()}}",
            "tZ_always_refresh_plugins_and_skills",
        )

        # 6. Global Root ErrorBoundary (__AgRootEB) above SettingsModal & Router to prevent #root unmount gray screens
        old_root_render = (
            'a=(C=k)=>{q.render(F.createElement(Tza.Provider,{value:g},F.createElement(hUe,{...A,featureManagerV2:C,routingConfig:p,updateService:h.updateService,fileSystemProviders:h.fileSystemProviders,MermaidDiagramComponent:bUe,WebEffects:h.WebEffects,diagnosticsService:h.diagnosticsService,settingsSyncedState:h.settingsSyncedState})))};'
        )
        new_root_render = (
            'var __AgRootEB=class extends F.Component{constructor(pr){super(pr);this.state={err:null,retries:0}}static getDerivedStateFromError(er){return{err:er||Error("UI render error")}}componentDidCatch(er,inf){try{console.error("[AGY RootErrorBoundary]",er,inf&&inf.componentStack)}catch(_e){}if(this.state.retries<1){var _s=this;setTimeout(function(){try{if(window.history&&window.location&&window.location.search.indexOf("settingsOpen")!==-1){var _u=new URL(window.location.href);_u.searchParams.delete("settingsOpen");_u.searchParams.delete("settingsScreen");window.history.replaceState(window.history.state,"",_u.pathname+_u.search+_u.hash)}}catch(_e2){}_s.setState(function(st){return{err:null,retries:st.retries+1}})},60)}}render(){if(!this.state.err)return this.props.children;if(this.state.retries<1)return null;var _msg=String(this.state.err&&(this.state.err.message||this.state.err)||"Unexpected UI error");return F.createElement("div",{"data-testid":"agy-root-error-fallback",style:{display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",height:"100vh",width:"100vw",padding:"24px",boxSizing:"border-box",background:"var(--background,#101010)",color:"var(--foreground,#f4f4f5)",fontFamily:"system-ui,-apple-system,sans-serif",textAlign:"center",gap:"12px"}},F.createElement("div",{style:{fontSize:"16px",fontWeight:600}},"Interface recovered from a view error"),F.createElement("div",{style:{fontSize:"12px",opacity:.72,maxWidth:"440px",wordBreak:"break-word"}},_msg),F.createElement("div",{style:{display:"flex",gap:"10px",marginTop:"6px"}},F.createElement("button",{type:"button",onClick:()=>this.setState({err:null}),style:{padding:"8px 14px",borderRadius:"8px",border:"1px solid rgba(128,128,128,0.35)",background:"transparent",color:"inherit",fontSize:"13px",cursor:"pointer"}},"Retry View"),F.createElement("button",{type:"button",onClick:()=>{try{window.location.reload()}catch(_e){}},style:{padding:"8px 14px",borderRadius:"8px",border:"none",background:"#3b82f6",color:"#fff",fontSize:"13px",fontWeight:500,cursor:"pointer"}},"Reload Interface")))}};'
            'a=(C=k)=>{q.render(F.createElement(__AgRootEB,null,F.createElement(Tza.Provider,{value:g},F.createElement(hUe,{...A,featureManagerV2:C,routingConfig:p,updateService:h.updateService,fileSystemProviders:h.fileSystemProviders,MermaidDiagramComponent:bUe,WebEffects:h.WebEffects,diagnosticsService:h.diagnosticsService,settingsSyncedState:h.settingsSyncedState}))))};'
        )
        content = must_replace(content, old_root_render, new_root_render, "root_error_boundary")
        content = apply_application_tab_patch(content)
        content = apply_android_sandbox_capability_patch(content)
        content = apply_lexical_composer_bidi_patch(content)
        content = apply_gemini_api_key_patch(content)
        content = apply_plugin_oauth_and_pdf_patch(content)

    content = patch_online_banner_fix(content)
    content = patch_conversation_search_all(content)
    content = patch_lexical_android_select_delete(content)
    content = patch_auto_retry_on_internet(content)

    assert "Desktop Mode" not in content, "Desktop Mode must not be present in Android main.js"

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

    print("[web-patch-2.40.0] Successfully patched Android main.js (v2.40.0 + Search + OnlineBanner + SelectAll)!")
    return True


OLD_MP_BLOCK_V3 = ""  # For fresh base files where it is not yet replaced


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "web/main.js"
    if not patch_main(path):
        sys.exit(1)
