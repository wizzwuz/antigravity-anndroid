#!/usr/bin/env python3
"""
web/patch_main.py - Dynamic patcher for web/main.js (Antigravity v2.37.1 Android UI).

Applies upstream v2.37.1 Android UI patches plus dev patches:
  - Offline conversation access & false-positive "No internet" banner fix
  - Multi-conversation task progress & silent completion notifications
  - Lexical punctuation cursor fix & native Android Select-All/Delete
  - Backup & Restore screen, Notification Settings, Convo Switcher & Search All
"""

import os
import re
import sys


def must_replace(content, old, new, label):
    cnt = content.count(old)
    if cnt != 1:
        raise RuntimeError(f"[web-patch-2.37.1] expected count=1 for {label}, got {cnt}")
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
    'searchMarketplace:async t=>{' + LOADER_INIT_V3 + ';'
    'var _SMR=Wja.file.messages.find(m=>m.name==="SearchMarketplaceResponse")||Wja.file.messages[514],'
    '_q=(t.query??"").trim().toLowerCase(),_gid=t.groupId??"",_pt=t.pageToken??"";'
    'var [_cat,_sr]=await Promise.all([window.__agLoadMarketplaceCatalog().catch(()=>null),_gid==="built-for-android"?Promise.resolve(null):f(v=>v.searchMarketplace(kc(Wja,{query:t.query??"",groupId:_gid,pageToken:_pt}))).catch(()=>null)]);'
    'try{var _allCat=(_cat&&_cat.search&&_cat.search.customizations)||[],_allGrps=(_cat&&_cat.search&&_cat.search.groups)||[],_hasLive=!!(_sr&&_sr.customizations&&_sr.customizations.length>0);'
    'if(_pt&&_hasLive){var _natRaw=_allCat.filter(x=>x._androidNative);if(_natRaw.length>0){var _natMsg=tf(_SMR,{customizations:_natRaw,groups:[]},{ignoreUnknownFields:!0}),_nm=new Map((_natMsg.customizations||[]).map(x=>[x.id,x]));_sr.customizations=_sr.customizations.map(x=>_nm.get(x.id)||x)}return _sr}'
    'var _srcItems=_hasLive?_allCat.filter(x=>x._androidNative):_allCat,_srcGrps=_hasLive?_allGrps.filter(x=>x.id==="built-for-android"||x._androidNative):_allGrps;'
    'if(_gid){var _g=_allGrps.find(x=>x.id===_gid);_srcItems=_g?_srcItems.filter(x=>_g.memberIds&&_g.memberIds.includes(x.id)):[]}'
    'if(_q){_srcItems=_srcItems.filter(x=>(x.displayName||"").toLowerCase().includes(_q)||(x.id||"").toLowerCase().includes(_q)||(x.description||"").toLowerCase().includes(_q))}'
    'var _localMsg=tf(_SMR,{customizations:_srcItems,groups:_q||_gid?[]:_srcGrps},{ignoreUnknownFields:!0});'
    'if(_hasLive){var _fullNatMsg=tf(_SMR,{customizations:_allCat.filter(x=>x._androidNative),groups:[]},{ignoreUnknownFields:!0}),_natById=new Map((_fullNatMsg.customizations||[]).map(x=>[x.id,x])),_seen=new Set((_localMsg.customizations||[]).map(x=>x.id)),_merged=(_localMsg.customizations||[]).slice();'
    'for(var _it of _sr.customizations){var _rep=_natById.get(_it.id)||_it;if(!_seen.has(_rep.id)){_seen.add(_rep.id);_merged.push(_rep)}}'
    'var _gSeen=new Set((_localMsg.groups||[]).map(x=>x.id)),_mGrps=_q||_gid?[]:(_localMsg.groups||[]).slice();'
    'if(!_q&&!_gid&&_sr.groups){for(var _gp of _sr.groups){if(!_gSeen.has(_gp.id)){_gSeen.add(_gp.id);_mGrps.push(_gp)}}}'
    '_localMsg.customizations=_merged;_localMsg.groups=_mGrps;_localMsg.nextPageToken=_sr.nextPageToken||""}'
    'return _localMsg}catch(_e2){return _sr||tf(_SMR,{customizations:[],groups:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceCustomization:async t=>{' + LOADER_INIT_V3 + ';'
    'var _GCR=Zja.file.messages.find(m=>m.name==="GetMarketplaceCustomizationResponse")||Zja.file.messages[535],'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_localItem=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===t.id),_localDet=(_cat&&_cat.details&&_cat.details[t.id])||(_localItem?{customization:_localItem}:null);'
    'if((_localItem&&_localItem._androidNative)||(_localDet&&_localDet.customization&&_localDet.customization._androidNative)){return tf(_GCR,_localDet,{ignoreUnknownFields:!0})}'
    'try{var _gr=await f(v=>v.getMarketplaceCustomization(kc(Zja,{id:t.id,includePreview:t.includePreview??!1})));if(_gr&&_gr.customization)return _gr}catch(_e){}'
    'return tf(_GCR,_localDet||{},{ignoreUnknownFields:!0})},'
    'getMarketplaceBundles:async t=>{var _GBR=Vja.file.messages.find(m=>m.name==="GetMarketplaceBundlesResponse")||Vja.file.messages[512];try{return await f(v=>v.getMarketplaceBundles(kc(Vja,{ids:t.ids??[]})))}catch(_e){return tf(_GBR,{bundles:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceFeatured:async()=>{' + LOADER_INIT_V3 + ';'
    'var _GFR=Xja.file.messages.find(m=>m.name==="GetMarketplaceFeaturedResponse")||Xja.file.messages[526];'
    'try{var _fr=await f(t=>t.getMarketplaceFeatured(kc(Xja,{})));if(_fr&&_fr.featured&&_fr.featured.length>0)return _fr}catch(_e){}'
    'try{var _cat=await window.__agLoadMarketplaceCatalog();return tf(_GFR,{featured:((_cat&&_cat.featured)||[]).filter(x=>x.id!=="android-featured-hero"),customizations:(_cat&&_cat.search&&_cat.search.customizations)||[]},{ignoreUnknownFields:!0})}catch(_e2){return tf(_GFR,{featured:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getOnboardingPersonas:async()=>f(t=>t.getOnboardingPersonas(kc(Yja,{}))),'
    'installCustomization:async t=>{' + LOADER_INIT_V3 + ';'
    'var _ICR=$ja.file.messages.find(m=>m.name==="InstallCustomizationResponse")||$ja.file.messages[538],'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_c=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===t.id),_pname=(t.id||"").split("/").pop(),_url=(_c&&_c.source&&_c.source.archive&&_c.source.archive.url)||"",_mp=(_c&&_c.marketplace)||"antigravity-plugins-official",_ver=(_c&&_c.version)||"1.0.0",_isNat=!!(_c&&_c._androidNative)||["agy-video-studio","agy-office-studio","agy-device-hub","craft-anything","chrome-devtools-plugin","android-cli-plugin","science"].includes(_pname);'
    'if(_isNat&&window.Android&&window.Android.installMarketplacePlugin){try{var _njr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,t.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return tf(_ICR,_njr,{ignoreUnknownFields:!0})}catch(_ne){}}'
    'try{var _ir=await f(v=>v.installCustomization(kc($ja,{id:t.id,bundleId:t.bundleId})));if(_ir&&_ir.success){try{window.Android&&window.Android.postProcessInstalledPlugin&&window.Android.postProcessInstalledPlugin(_pname)}catch(_pe){}return _ir}}catch(_e){}'
    'try{if(window.Android&&window.Android.installMarketplacePlugin){var _jr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,t.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return tf(_ICR,_jr,{ignoreUnknownFields:!0})}}catch(_e2){return tf(_ICR,{success:!1,message:String(_e2)},{ignoreUnknownFields:!0})}'
    'return tf(_ICR,{success:!1,message:"Marketplace install unavailable"},{ignoreUnknownFields:!0})},'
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
    old_before_load = 'beforeLoad:({context:c})=>{var d=c.onboardingState;c.hasOnboardingScreens&&d!==2&&(Jmd(),Dmd(),cn({to:"/onboarding",search:Cra,replace:!0,throw:!0}))}'
    new_before_load = (
        'beforeLoad:({context:c})=>{var d=c.onboardingState;'
        'var _isOff=(typeof window!=="undefined"&&window.Android&&window.Android.isNetworkConnected&&!window.Android.isNetworkConnected())||(typeof navigator!=="undefined"&&!navigator.onLine);'
        '!_isOff&&c.hasOnboardingScreens&&d!==2&&(Jmd(),Dmd(),cn({to:"/onboarding",search:Cra,replace:!0,throw:!0}))}'
    )
    content = must_replace(content, old_before_load, new_before_load, "offline_bypass_landing_layout_onboarding")

    # 3. In onDidRequestLoginFlow: bypass login redirection when offline
    old_login_req = 'var J=g?.onDidRequestLoginFlow?.(()=>{if(!nN(E.current)&&n){k(!0);let I=D.current;l({to:"/onboarding",replace:!0,search:K=>Dra(I,K.project)})}});'
    new_login_req = (
        'var J=g?.onDidRequestLoginFlow?.(()=>{'
        'var _isOff=(typeof window!=="undefined"&&window.Android&&window.Android.isNetworkConnected&&!window.Android.isNetworkConnected())||(typeof navigator!=="undefined"&&!navigator.onLine);'
        'if(!_isOff&&!nN(E.current)&&n){k(!0);let I=D.current;l({to:"/onboarding",replace:!0,search:K=>Dra(I,K.project)})}'
        '});'
    )
    content = must_replace(content, old_login_req, new_login_req, "offline_bypass_onDidRequestLoginFlow")

    return content


def patch_online_banner_fix(content):
    """Fix 2: Eliminates false-positive 'No internet. Agent features may not work.' banner."""
    if "/*__agyOnlineBannerFix*/" in content:
        return content

    # 1. Update XEb hook to consult window.Android.isNetworkConnected()
    old_ac = 'var XEb=()=>{var [a,b]=(0,F.useState)(!0);(0,F.useEffect)(()=>{var c=()=>{b(()=>navigator.onLine)};c();window.addEventListener("online",c);window.addEventListener("offline",c);return()=>{window.removeEventListener("online",c);window.removeEventListener("offline",c)}},[void 0,void 0]);return{isOnline:a}};'
    new_ac = (
        '/*__agyOnlineBannerFix*/'
        'var XEb=()=>{var [a,b]=(0,F.useState)(!0);(0,F.useEffect)(()=>{var c=()=>{'
        'var _on=navigator.onLine;'
        'try{if(window.Android&&typeof window.Android.isNetworkConnected==="function"){_on=window.Android.isNetworkConnected()}}catch(_e){}'
        '_on||(navigator&&navigator.onLine&&(_on=!0));'
        'b(()=>_on)'
        '};c();var _it=setInterval(c,5000);window.addEventListener("online",c);window.addEventListener("offline",c);return()=>{clearInterval(_it);window.removeEventListener("online",c);window.removeEventListener("offline",c)}},[void 0,void 0]);return{isOnline:a}};'
    )
    content = must_replace(content, old_ac, new_ac, "ac_is_online_check_native")

    # 2. Update jId banner component to re-verify connectivity before rendering warning
    old_zxd = 'var jId=({isOnline:a})=>a?null:F.createElement("div",{className:"w-full bg-muted px-3 flex-1 flex items-center gap-2"},F.createElement(oz,{name:"warning",className:"h-4 w-4 shrink-0 text-yellow-500"}),F.createElement("span",{className:"text-foreground"},"No internet. Agent features may not work."));'
    new_zxd = (
        'var jId=({isOnline:a})=>{'
        'var _realOnline=a;'
        'try{if(!_realOnline&&typeof window!=="undefined"&&window.Android&&typeof window.Android.isNetworkConnected==="function"){_realOnline=window.Android.isNetworkConnected()}}catch(_e){}'
        'return _realOnline?null:F.createElement("div",{className:"w-full bg-muted px-3 flex-1 flex items-center gap-2"},F.createElement(oz,{name:"warning",className:"h-4 w-4 shrink-0 text-yellow-500"}),F.createElement("span",{className:"text-foreground"},"No internet. Agent features may not work."))};'
    )
    content = must_replace(content, old_zxd, new_zxd, "zxd_banner_native_check")

    return content


def patch_task_notifications(content):
    """Fix 3 & Fix 4: Multi-conversation task notifications & mute task completion sound."""
    if "__agyTaskProgressAlertsInjected_v2" in content:
        return content

    pattern = r"function Iab\(\)\{.*?\};(?=var Jab=)"
    if not re.search(pattern, content, re.DOTALL):
        raise RuntimeError("could not find Iab block in main.js")

    new_g7a = """function Iab(){/*__agyTaskProgressAlertsInjected_v2*/
var a=new Set,b=new Set,c,d="Antigravity",f={},g,h,k=()=>{},
_activeTasks=new Set,
l=(...p)=>{if(h===void 0)return!1;var q=new Set;p=p.filter(t=>!!t);for(var r=p.pop();r!==void 0;r=p.pop()){if(q.has(r)||q.size>=16)continue;q.add(r);if(h(r))return!0;(r=(r=k(r))&&Co(r))&&p.push(r)}return!1},
m=p=>{
var q=new Map,r=[];
for(let [t,v]of p)p=v,q.set(p,t),r.push(p);
Eab(a,r,t=>{
var v=t.summary.workspaces?.[0]?.workspaceFolderAbsoluteUri,
w=t.step.step?.metadata?.sourceTrajectoryStepInfo?.cascadeId||q.get(t.summary)||t.summary.trajectoryId,
z,y;
a:{
var x=t.step,y0=x.step;
if(y0){
var z0=Of(y0).step;
if(z0.case){
switch(z0.case){
case "runCommand":y0=z0.value;z="Requesting your permission in Terminal:";y=`Command: ${y0.commandLine}`;break;
case "openBrowserUrl":y0=z0.value;z="Requesting your permission to open URL:";y=`URL: ${y0.url}`;break;
case "askQuestion":y0=z0.value;let A=y0.questions?.length??0;z=A>1?"The agent has questions for you:":"The agent has a question for you:";y=y0.questions?.[0]?.question||(A>1?"Click to respond to the questions.":"Click to respond to the question.");break;
default:z0=y0.requestedInteraction?.interaction,(y0=z0?.case==="permission"?z0.value.resource?.target:void 0)?(z="Requesting your permission:",y=y0):(z="Action requires your attention",y="The agent is waiting for your input.")
}
v={id:x.stepIndex.toString()+w,title:z,body:y,payload:{cascadeId:w,workspaceUri:v,type:"request_action"}};
break a
}
}
v=void 0
}
x=Co(t.summary)??void 0;
if(v&&!l(w,q.get(t.summary),x)){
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
let t=r;
_activeTasks.delete(p);
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.cancelNotification==="function"){
window.Android.cancelNotification("cascade_prog_"+p,0);
}
}catch(_){}
if(t.latestExecutorTerminationReason===L.ExecutorTerminationReason.USER_CANCELED)continue;
let v=t.annotations?.coordinator?SF(t):t.summary;
try{
if(typeof window!=="undefined"&&window.Android&&typeof window.Android.postNotification==="function"){
var _cTitle="Antigravity Task Completion",_cBody=v?`Agent finished: ${v}`:("Task completed in "+(t.title||"conversation"));
window.Android.postNotification("task_alerts_completion",_cTitle,_cBody,p,!1,-1);
}
}catch(_){}
if(!l(p,Co(t)??void 0)){
c?.({id:`agent-finished-${p}-${t.stepCount??0}`,title:d,body:v?`Agent finished: ${v}`:"Agent finished",payload:{cascadeId:p,type:"request_action",workspaceUri:void 0}});
}
}
};
return p=>{
k=q=>Yo(p.getState())[q];
return q=>r=>{
if(Gab.match(r)){
var t=r.payload,v=t.appName;
let w=t.soundFiles,x=t.playSound,y=t.isConversationInView;
if(w){w.cascadeDone="";}
c=t.sendNotification;
d=Hab(v);
f=w;
g=x;
h=y;
t=Object.entries(Yo(p.getState()));
Fab(b,t.filter(([,z])=>!Jo(z)),[]);
m(t.filter(([,z])=>!Jo(z)||Co(z)!==null));
return q(r)
}
if(So.match(r)){
t=q(r);
if(c){
v=r.payload;
let deletes=v.deletes,updates=v.updates.filter(([,w])=>No(w.source));
let _finishedFromActive=[];
try{
if(typeof window!=="undefined"&&window.Android){
for(let [rCid,rSumm] of updates){
var isRunning = rSumm && !rSumm.killed && !!rSumm.notFullyIdle && rSumm.status!==L.CascadeRunStatus.IDLE && rSumm.status!==1 && (rSumm.status===L.CascadeRunStatus.RUNNING || rSumm.status===L.CascadeRunStatus.BUSY || rSumm.status===2 || rSumm.status===4);
if(isRunning){
if(!_activeTasks.has(rCid)){
_activeTasks.add(rCid);
window.Android.postNotification("task_progress","Antigravity Task Progress","Running task in "+(rSumm.title||"conversation"),rCid,!0,-1);
}
}else{
if(_activeTasks.has(rCid)){
_activeTasks.delete(rCid);
if(rSumm&&!rSumm.killed&&!rSumm.notFullyIdle&&rSumm.latestExecutorTerminationReason!==L.ExecutorTerminationReason.USER_CANCELED){
_finishedFromActive.push([rCid,rSumm]);
}
}
try{window.Android&&window.Android.cancelNotification&&window.Android.cancelNotification("cascade_prog_"+rCid,0);}catch(_){}
}
}
for(let delCid of (deletes||[])){
_activeTasks.delete(delCid);
try{window.Android&&window.Android.cancelNotification&&window.Android.cancelNotification("cascade_prog_"+delCid,0);}catch(_){}
}
}
}catch(_){}
let _fabDone=Fab(b,updates.filter(([,w])=>!Jo(w)),deletes);
let _doneMap=new Map(_fabDone);
for(let [fCid,fSumm] of _finishedFromActive){if(!_doneMap.has(fCid))_doneMap.set(fCid,fSumm);}
n([..._doneMap]);
m(updates.filter(([,w])=>!Jo(w)||Co(w)!==null));
}
return t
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
    old_sound = 'soundFiles:{cascadeDone:"/antigravityCascadeDone.mp3"'
    new_sound = 'soundFiles:{cascadeDone:""'
    content = must_replace(content, old_sound, new_sound, "mute_cascadeDone_sound_file")

    return content


def patch_lexical_punctuation_cursor_fix(content):
    """Fix 5: Lexical cursor jumping before punctuation mark on Android."""
    if "/*__agyPunctuationCursorFixed*/" in content:
        return content

    # 1. Disable postDeleteSelectionToRestore rollback on selection change
    old_rollback = (
        'var m=wv();if(k.postDeleteSelectionToRestore&&Nv(m)&&m.isCollapsed()){var n=m.anchor,p=k.postDeleteSelectionToRestore.anchor;'
        'if(n.key===p.key&&n.offset===p.offset+1||n.offset===1&&Dv(p).is(Dv(n).getPreviousSibling()))m=k.postDeleteSelectionToRestore.clone(),xv(m)}k.postDeleteSelectionToRestore=null;if(Nv(m)){'
    )
    new_rollback = (
        '/*__agyPunctuationCursorFixed*/'
        'var m=wv();k.postDeleteSelectionToRestore=null;if(Nv(m)){'
    )
    content = must_replace(content, old_rollback, new_rollback, "lexical_disable_punctuation_cursor_rollback")

    # 2. Never store postDeleteSelectionToRestore after Android backward delete
    old_store = '(pv(d,\nXt,!0),g=wv(),Mt&&Nv(g)&&g.isCollapsed()&&(f.postDeleteSelectionToRestore=g,setTimeout(()=>f.postDeleteSelectionToRestore=null)))'
    new_store = '(pv(d,\nXt,!0),g=wv(),Mt&&Nv(g)&&g.isCollapsed()&&(f.postDeleteSelectionToRestore=null))'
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

    # 2. Add to mobile settings screen list in Kfc
    content = must_replace(
        content,
        'c=[...d.filter(w=>w!=="Account"),...f,...(c?["Provide Feedback"]:[])];',
        'c=[...d.filter(w=>w!=="Account"),...f,...(c?["Provide Feedback"]:[]),"Backup and Restore"];',
        "A0b_mobile_settings_list"
    )

    # 3. Add to screen resolver
    content = must_replace(
        content,
        'case "Provide Feedback":return F.createElement(i$b,null);',
        'case "Provide Feedback":return F.createElement(i$b,null);case "Backup and Restore":return F.createElement(BackupRestoreScreen,null);',
        "screen_resolver_backup_restore"
    )

    # 4. Add to desktop settings sidebar
    content = must_replace(
        content,
        'onClick:()=>{S(sG("Provide Feedback"));A("")},isActive:U&&f==="Provide Feedback"',
        'onClick:()=>{S(sG("Provide Feedback"));A("")},isActive:U&&f==="Provide Feedback"}),F.createElement(tY,{text:"Backup and Restore",label:d("Backup and Restore"),veIndex:Cic("Backup and Restore"),onClick:()=>{S(sG("Backup and Restore"));A("")},isActive:U&&f==="Backup and Restore"',
        "desktop_settings_sidebar_backup_restore"
    )

    # 5. Add to desktop settings screen view container
    content = must_replace(
        content,
        'h&&F.createElement("div",{style:{display:b==="Provide Feedback"?"block":"none"}},F.createElement(i$b,\nnull))',
        'h&&F.createElement("div",{style:{display:b==="Provide Feedback"?"block":"none"}},F.createElement(i$b,\nnull)),F.createElement("div",{style:{display:b==="Backup and Restore"?"block":"none"}},F.createElement(BackupRestoreScreen,null))',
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
    content = must_replace(content, 'var i$b=F.memo(function(){', backup_restore_comp.replace("E.", "F.").replace("(rx,", "(oz,") + 'var i$b=F.memo(function(){', "cVb_inject_BackupRestoreScreen")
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
    old_r0b = 'var Gfc=()=>{var a=rk(),b=a.get("notificationsSettings")??!1'
    new_r0b = 'var Gfc=()=>{var a=rk(),b=!0'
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
var iac=()=>F.createElement(NotificationSettingsScreen,null);"""

    iac_pat = r'var iac=\(\)=>\{var a=rk\(\)\.get\("notificationsSettings"\)\?\?!1.*?screen:"Notifications".*?null\};'
    iac_matches = re.findall(iac_pat, content, re.DOTALL)
    if len(iac_matches) != 1:
        raise RuntimeError(f"[web-patch-2.37.1] expected count=1 for cWb_replace_notification_settings, got {len(iac_matches)}")
    content = re.sub(iac_pat, lambda _m: notification_settings_comp.replace("E.", "F.").replace("(rx,", "(oz,"), content, count=1, flags=re.DOTALL)
    print("  [OK] cWb_replace_notification_settings")

    return content


def patch_convo_switcher(content):
    """Deep linking hook window.__agyOpenConversation(cid) and router startup."""
    if "window.__agyOpenConversation=" in content:
        return content

    # 1. Hook IMd and define window.__agyOpenConversation
    old_sbd = 'function IMd(a){q7&&q7.navigate({to:"/c/$cascadeId",params:{cascadeId:a}})}'
    new_sbd = (
        'function IMd(a){if(q7){q7.navigate({to:"/c/$cascadeId",params:{cascadeId:a}})}}'
        'window.__agyOpenConversation=function(a){if(!a)return;var c=String(a).trim();'
        'try{if(typeof window.__agySwitchConversation==="function"){window.__agySwitchConversation(c);}}catch(_){}'
        'try{if(q7){q7.navigate({to:"/c/$cascadeId",params:{cascadeId:c}});}else{window.__agyPendingCascadeId=c;}}catch(_){window.__agyPendingCascadeId=c;}};'
    )
    content = must_replace(content, old_sbd, new_sbd, "sbd_open_conversation_global")

    # 2. Hook router creation to flush pending cascade ID
    old_router = 'q7=p=new $va({routeTree:EMd,history:q,InnerWrap:k,context:kMd,basepath:p.basepath,parseSearch:GMd,stringifySearch:HMd})'
    new_router = (
        'q7=p=new $va({routeTree:EMd,history:q,InnerWrap:k,context:kMd,basepath:p.basepath,parseSearch:GMd,stringifySearch:HMd});'
        'try{if(window.__agyPendingCascadeId){'
        'var _pendCid=window.__agyPendingCascadeId;'
        'window.__agyPendingCascadeId=null;'
        'setTimeout(()=>{window.__agyOpenConversation(_pendCid)},50);'
        '}}catch(_){}'
    )
    content = must_replace(content, old_router, new_router, "router_flush_pending_cascade_init")

    # 3. Hook initial memory router path
    old_mem = 'case "memory":q=Jra({initialEntries:[p.historyType.initialPath??"/"]});break b;'
    new_mem = 'case "memory":q=Jra({initialEntries:[((typeof window!=="undefined"&&window.__agyPendingCascadeId)?("/c/"+window.__agyPendingCascadeId):(p.historyType.initialPath??"/"))]});break b;'
    content = must_replace(content, old_mem, new_mem, "router_initial_memory_path_cascade")

    return content


def patch_conversation_search_all(content):
    """Integrates Android native searchConversations bridge, jump to message, and in-convo search."""
    if "window.__agyOpenInConvoSearch=" in content:
        return content

    # 1. In searchConversations: replace language server search with Android native ConversationSearchHelper
    old_search_call = 'let Q=P(await O(d({query:b,limit:H,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})));'
    new_search_call = (
        'let Q;'
        'try{'
        'if(typeof window!=="undefined"&&window.Android&&(typeof window.Android.searchConversations==="function"||typeof window.Android.searchAllConversations==="function")){'
        'var _fn=window.Android.searchConversations||window.Android.searchAllConversations;'
        'var _targetCid=(c&&c.targetCascadeId)||"";'
        'var _raw=_fn.call(window.Android,b,_targetCid),_parsed=JSON.parse(_raw||"[]");'
        'Q={results:_parsed,indexStale:!1,diskFull:!1}'
        '}else{'
        'Q=P(await O(d({query:b,limit:H,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})))'
        '}'
        '}catch(_se){'
        'Q=P(await O(d({query:b,limit:H,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})))'
        '}'
    )
    content = must_replace(content, old_search_call, new_search_call, "abc_search_all_conversations")

    # 2. In fJc: unique ID per match occurrence, format label with sender tag, snippet and match highlighting
    old_zac = r'function fJc(a,b){var c=aJc(a.snippetMatchRanges),{snippet:d,matches:f}=bJc(a.snippet,c);(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title.trim().toLowerCase().includes(c)&&(d="",f=void 0);return{type:"basic",item:{id:a.sideQuestionCascadeId?`${a.cascadeId}::${a.sideQuestionCascadeId}`:a.cascadeId,label:a.title||"Untitled Conversation"'
    new_zac = (
        'function fJc(a,b){var c=aJc(a.snippetMatchRanges),{snippet:d,matches:f}=bJc(a.snippet,c);'
        r'(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title&&a.title.trim().toLowerCase().includes(c)&&a.matchedStepIndex===void 0&&(d="",f=void 0);'
        'var _senderTag=a.sender==="user"?"[User] ":(a.sender==="agent"?"[Agent] ":"");'
        'var _stepSuffix=a.matchedStepIndex!==void 0?" \u00b7 Step "+a.matchedStepIndex:"";'
        '_lbl=_senderTag+(a.title||"Untitled Conversation")+_stepSuffix,'
        '_uid=a.uniqueId||(a.cascadeId+":"+(a.matchedStepIndex!==void 0?a.matchedStepIndex:"0")+":"+(a.startOffset||0));'
        'return{type:"basic",item:{id:_uid,cascadeId:a.cascadeId,matchedStepIndex:a.matchedStepIndex,snippet:a.snippet,queryMatches:a.snippetMatchRanges,sender:a.sender,matchText:a.matchText,label:_lbl'
    )
    content = must_replace(content, old_zac, new_zac, "zac_unique_item_and_step_label")

    # 3. In selectOrClose: jump to conversation and step with sender and matchText
    old_select_close = 'selectOrClose:T=>{X(T);if(T){var ea=cJc(T.id,Q);f(ea??{cascadeId:T.id})}d()}'
    new_select_close = (
        'selectOrClose:T=>{X(T);if(T){'
        'var ea=cJc(T.id,Q);'
        'var _cid=(T.cascadeId||(ea&&ea.cascadeId)||T.id||"").split(":")[0];'
        'var _step=T.matchedStepIndex!==void 0?T.matchedStepIndex:(ea&&ea.matchedStepIndex);'
        'var _snip=T.snippet||(ea&&ea.snippet)||"";'
        'var _sender=T.sender||(ea&&ea.sender)||"";'
        'var _matchText=T.matchText||(ea&&ea.matchText)||(b||"").trim();'
        'window.__agPendingConvoJump={cascadeId:_cid,stepIndex:_step,snippet:_snip,sender:_sender,query:_matchText,time:Date.now()};'
        'typeof window.__agTriggerPendingJump==="function"&&window.__agTriggerPendingJump();'
        'f(ea??{cascadeId:_cid})}d()}'
    )
    content = must_replace(content, old_select_close, new_select_close, "selectOrClose_step_jump")

    # 4. In z3c: add data-step-index to user message row
    old_fxc = 'var z3c=({userStep:a,userStepIndex:b,sendError:c,stackPosition:d})=>{var f=FP();return F.createElement("div",{className:"flex w-full flex-row"},'
    new_fxc = 'var z3c=({userStep:a,userStepIndex:b,sendError:c,stackPosition:d})=>{var f=FP();return F.createElement("div",{className:"flex w-full flex-row","data-step-index":b},'
    content = must_replace(content, old_fxc, new_fxc, "fxc_user_step_index_attr")

    # 5. Inject window.__agTriggerPendingJump and window.__agyOpenInConvoSearch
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
        r'var snipClean=(jump.snippet||"").replace(/^[.\s\u2026]+|[.\s\u2026]+$/g,"").trim().toLowerCase();'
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
        'hud.style.cssText="position:fixed;top:60px;right:18px;z-index:9999;display:flex;align-items:center;gap:6px;background:rgba(28,28,30,0.95);backdrop-filter:blur(10px);border:1px solid rgba(255,255,255,0.18);border-radius:24px;padding:5px 12px;box-shadow:0 8px 24px rgba(0,0,0,0.45);color:#fff;font-family:sans-serif;font-size:13px;";'
        'hud.innerHTML=\'<span style="opacity:0.7">&#x1F50D;</span><input id="agy-in-convo-input" type="text" placeholder="Search in this conversation..." style="background:transparent;border:none;outline:none;color:#fff;font-size:13px;width:170px;"/><span id="agy-in-convo-count" style="font-size:11px;opacity:0.7;min-width:32px;text-align:center;">0/0</span><button id="agy-in-convo-prev" style="background:none;border:none;color:#fff;cursor:pointer;padding:2px 4px;font-size:11px;" title="Previous">&#x25B2;</button><button id="agy-in-convo-next" style="background:none;border:none;color:#fff;cursor:pointer;padding:2px 4px;font-size:11px;" title="Next">&#x25BC;</button><button id="agy-in-convo-close" style="background:none;border:none;color:#aaa;cursor:pointer;padding:2px 4px;font-size:13px;font-weight:bold;" title="Close">&#x2715;</button>\';'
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
        '},!0))'
    )
    if "window.__agTriggerPendingJump=" not in content:
        content = jump_helper + content

    return content


def patch_auto_retry_on_internet(content):
    """Ported from 59af0c9: auto-retry failed requests/turns when internet reconnects."""
    v_target = 'z=A=>({label:A,\nonClick:()=>{t({type:7,cascadeId:v})}});'
    v_injected = (
        'z=A=>{'
        'try{if(typeof window!=="undefined")window.__agyPendingRetry=()=>{try{t({type:7,cascadeId:v})}catch(_){}};}catch(_){}'
        'return {label:A,onClick:()=>{try{if(window.__agyPendingRetry)window.__agyPendingRetry=null;}catch(_){}t({type:7,cascadeId:v})}};'
        '};'
    )
    if v_target in content:
        content = must_replace(content, v_target, v_injected, "auto_retry_builder_hook")

    net_hook = '/* AGY AutoRetry Hook */'
    if net_hook not in content:
        listener = (
            ';/* AGY AutoRetry Hook */(function(){try{if(typeof window!=="undefined"&&!window.__agyAutoRetryInstalled){'
            'window.__agyAutoRetryInstalled=!0;'
            'var triggerRetry=function(){'
            'setTimeout(function(){'
            'if(typeof window.__agyPendingRetry==="function"){'
            'try{console.log("[AGY AutoRetry] Internet reconnected, auto-retrying...");window.__agyPendingRetry();window.__agyPendingRetry=null;return;}catch(_){}'
            '}'
            'try{'
            'var btns=document.querySelectorAll("button");'
            'for(var i=0;i<btns.length;i++){'
            'var txt=(btns[i].textContent||"").trim();'
            'if(txt==="Retry"||txt==="Try again"){'
            'console.log("[AGY AutoRetry] Clicking button on network restore:",txt);'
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

    old_target = 'function HAb(a){PA(()=>Rt(GAb(a),eAb(a)),[a])};'
    new_target = (
        'function HAb(a){PA(()=>Rt(GAb(a),eAb(a)),[a])};'
        'if(typeof window!=="undefined")window.__agySelectAllInEditor=function(){try{'
        'var el=document.activeElement;'
        'var ed=el&&(el.__lexicalEditor||(el.closest&&el.closest(\'[contenteditable="true"]\')&&el.closest(\'[contenteditable="true"]\').__lexicalEditor));'
        'if(!ed){var bx=document.getElementById("antigravity.agentSidePanelInputBox");var ce=bx&&bx.querySelector(\'[contenteditable="true"]\');ed=ce&&ce.__lexicalEditor;}'
        'if(!ed)return!1;'
        'ed.update(function(){var r=ed.getEditorState()._nodeMap.get("root");r&&r.select&&r.select(0,r.getChildrenSize());},{discrete:!0});'
        'return!0;}catch(_){return!1;}};'
    )
    content = must_replace(content, old_target, new_target, "lexical_expose_select_all_helper")
    return content



def apply_application_tab_patch(content):
    content = must_replace(
        content,
        'Shortcuts:X$,App:{feature:{visible:!1},applyFirst:[{runtimeGating:{host:[nj.Electron,nj.Web.Desktop.RemoteControl,nj.Web.Mobile.RemoteControl]},feature:{visible:!0}}],important:[W$]}}',
        'Shortcuts:X$,App:{feature:{visible:!0}}}',
        "Dae_App_visible",
    )
    content = must_replace(
        content,
        '$de={App:{feature:{visible:!1}}}',
        '$de={App:{feature:{visible:!0}}}',
        "xbe_App_visible",
    )
    content = must_replace(
        content,
        'return F.createElement(VV,{title:"Application",description:`Manage ${b} app settings.`},F.createElement(IW,{screen:"App"})',
        'return F.createElement(VV,{title:"Application",description:`Manage ${b} app settings.`},F.createElement("div",{id:"agy-application-settings-anchor",className:"flex flex-col gap-8 w-full"}),F.createElement(IW,{screen:"App"})',
        "B7b_application_anchor",
    )
    content = must_replace(
        content,
        'var E6b=({title:a="Notifications"})=>{var b=sd().core.notificationService,c=(0,F.useCallback)(async()=>{var d=e,f=e;try{f(await d(b.openPreferences()))}finally{d()}},[b]);',
        'var E6b=({title:a="Notifications"})=>{var b=sd().core.notificationService,c=(0,F.useCallback)(async()=>{try{if(window.Android&&typeof window.Android.openAppSettings==="function"){window.Android.openAppSettings();return}}catch(_e){}var d=e,f=e;try{f(await d(b.openPreferences()))}finally{d()}},[b]);',
        "app_notifications_android_settings",
    )
    return content


def patch_main(file_path):
    if not os.path.isfile(file_path):
        print(f"[web-patch-2.37.0] file not found: {file_path}", file=sys.stderr)
        return False

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    if not (
        "Android.getTheme" in content
        and "__agMpSmartV3" in content
        and "__AgRootEB" in content
        and "agy-application-settings-anchor" in content
        and "F.createElement(ewd,null),q!==void 0" in content
    ):
        _need_base_patches = True
    else:
        _need_base_patches = False
        print("[web-patch-2.37.1] base v2.37.1 UI patches already present")

    if _need_base_patches:

        # 1a. Q0() system theme resolver via window.Android.getTheme()
        content = must_replace(
            content,
            'function Q0(){return typeof window!=="undefined"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}',
            'function Q0(){try{if(typeof window!=="undefined"&&window.Android&&typeof window.Android.getTheme==="function"){var _t=window.Android.getTheme();if(_t==="dark")return!0;if(_t==="light")return!1}if(typeof window!=="undefined"&&window.__AG_RESOLVED_THEME__){if(window.__AG_RESOLVED_THEME__==="dark")return!0;if(window.__AG_RESOLVED_THEME__==="light")return!1}}catch(_e){}return typeof window!=="undefined"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}',
            "Q0_system_theme",
        )

        # 1b. M3d(a) hostTheme=system resolver + unconditional startup call
        content = must_replace(
            content,
            'function M3d(a){if(typeof window!=="undefined"){var b=(new URLSearchParams(window.location.search)).get("hostTheme");b!=="dark"&&b!=="light"||Uh.setState(b);',
            'function M3d(a){if(typeof window!=="undefined"){var b=(new URLSearchParams(window.location.search)).get("hostTheme");b==="system"&&(b=typeof window!=="undefined"&&window.Android&&window.Android.getTheme?window.Android.getTheme():(typeof window!=="undefined"?window.__AG_RESOLVED_THEME__:void 0));b!=="dark"&&b!=="light"||Uh.setState(b);',
            "M3d_hostTheme",
        )
        content = must_replace(
            content,
            "d&&M3d(f?.router);",
            "M3d(f?.router);",
            "M3d_startup_call",
        )

        # 1c. Theme sync (window.Android.setTheme, __agOnSystemThemeChanged, setThemeByUser)
        content = must_replace(
            content,
            'A=E=>{m.setState(E);E=R0({hostTheme:b?Uh.getState():void 0,themeMode:E});var H=t.getState();H=E===2?H.light:H.dark;var J=S0(E);B=!0;try{M0(J,H,E,b)}finally{B=!1}l.setState(J);z(J)}',
            'A=E=>{m.setState(E);var _origE=E;E=R0({hostTheme:b?Uh.getState():void 0,themeMode:E});var H=t.getState();H=E===2?H.light:H.dark;var J=S0(E);B=!0;try{M0(J,H,E,b)}finally{B=!1}l.setState(J);try{var _m=J.uiTheme==="vs-dark"?"dark":"light",_thm=b||_origE!==1?_m:"system";window.__agSelectedTheme=_thm;window.Android&&window.Android.setTheme&&window.Android.setTheme(_thm)}catch(_e){}z(J)}',
            "theme_setTheme",
        )
        content = must_replace(
            content,
            ':window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",()=>{m.getState()===1&&A(1)});',
            ':(c=()=>{if(c._updating)return;c._updating=!0;try{var _cur=window.Android&&window.Android.getTheme?window.Android.getTheme():window.__AG_RESOLVED_THEME__;if((_cur==="dark"||_cur==="light")&&Uh.getState()!==_cur)Uh.setState(_cur)}catch(_e){}try{m.getState()===1&&A(1)}catch(_e){}try{typeof window!=="undefined"&&window.dispatchEvent(typeof CustomEvent==="function"?new CustomEvent("__ag_theme_change"):new Event("__ag_theme_change"))}catch(_e){}c._updating=!1},c._updating=!1,window.__agOnSystemThemeChanged=c,Uh.onDidChange(()=>{c._updating||c()}),window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",c));',
            "theme_system_listener",
        )
        content = must_replace(
            content,
            "pushUpdate:E=>{switch(E){case 2:E=2;break;case 3:E=1;break;case 1:E=3;break;default:E=1}C3d(a,E)}",
            'pushUpdate:E=>{var _orig=E;switch(E){case 2:E=2;break;case 3:E=1;break;case 1:E=3;break;default:E=1}C3d(a,E);A(_orig);try{var _um=_orig===2?"light":(_orig===3?"dark":"system");window.Android&&window.Android.setThemeByUser&&window.Android.setThemeByUser(_um)}catch(_e){}}',
            "theme_pushUpdate",
        )

        # 2. AuxPane v2 redesign + Overview [📄] popover button (ewd) on Mobile & Desktop
        content = must_replace(
            content,
            'auxPaneComponent:{feature:{overviewPanelMode:"outputs"}}',
            'auxPaneComponent:{feature:{overviewPanelMode:"full",redesignEnabled:!0}}',
            "auxPane_outputs_to_full",
        )
        content = must_replace(
            content,
            '!b&&F.createElement(F.Fragment,null,F.createElement(Owd,{cascadeId:t}),q!==void 0&&(q.kind!=="customView"||r.length>0)&&F.createElement(xY,{iconName:"dock_to_bottom",onClick:()=>{y()},"aria-label":"Toggle Side Panel",dataTestId:"mobile-toggle-aux-sidebar",size:"icon-touch",showAttentionDot:n}))',
            '!b&&F.createElement(F.Fragment,null,F.createElement(Owd,{cascadeId:t}),F.createElement(ewd,null),q!==void 0&&(q.kind!=="customView"||r.length>0)&&F.createElement(xY,{iconName:"dock_to_bottom",onClick:()=>{y()},"aria-label":"Toggle Side Panel",dataTestId:"mobile-toggle-aux-sidebar",size:"icon-touch",showAttentionDot:n}))',
            "mobile_header_ewd",
        )
        content = must_replace(
            content,
            'n=t?F.createElement(oHd,{content:Z,sidePanel:Y,statusBar:aa}):F.createElement(gId,',
            'n=t?F.createElement(oHd,{content:E,sidePanel:Y,statusBar:aa}):F.createElement(gId,',
            "mobile_oHd_with_overview_host",
        )
        content = must_replace(
            content,
            'function otd(a,b){a=b??a;',
            'function otd(a,b){a=a??b;',
            "otd_keep_open_when_count_positive",
        )
        content = must_replace(
            content,
            '{id:"modifiedFiles",title:"Modified Files",defaultEnabled:!1}',
            '{id:"modifiedFiles",title:"Modified Files",defaultEnabled:!0}',
            "enable_modifiedFiles_by_default",
        )
        content = must_replace(
            content,
            '{type:"fileView",id:"open-file",title:"Open File",icon:F.createElement(oz,{name:"draft",size:16}),veKey:"v31",onSelect:({logEvent:a,commandsService:b})=>\n{a("aux_new_tab_open_file_click");b?.executeCommand("openCommandPalette")}}',
            '{type:"fileView",id:"open-file",title:"Open File",icon:F.createElement(oz,{name:"draft",size:16}),veKey:"v31",onSelect:({logEvent:a,openSidePanelTab:b,panelScope:c})=>\n{a("aux_new_tab_open_file_click");b({type:"fileView",fileView:{}},void 0,{panelScope:c,keepOpen:!0,source:"new_tab_card"})}}',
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
            'y=Rh(Nj(b,"enable-sidecars"),D=>l&&(m||D));',
            'y=Th(!0);',
            "extensibility_y",
        )
        content = must_replace(
            content,
            'showUISidecars:Nj(b,"enable-ui-sidecars"),showDeclaredPermissions:Nj(b,"jetski-sidecar-declared-permissions"),',
            'showUISidecars:Th(!0),showDeclaredPermissions:Nj(b,"jetski-sidecar-declared-permissions"),',
            "extensibility_flags",
        )
        content = must_replace(
            content,
            'deletePlugin:async t=>f(async v=>{var w=kc(Jja);w.pluginId=t.pluginId;return v.deletePlugin(w)}),listPluginAuthProviders:async t=>f(v=>v.listPluginAuthProviders(kc(Kja,t??{}))),',
            'deletePlugin:async t=>{try{var _dr=await f(async v=>{var w=kc(Jja);w.pluginId=t.pluginId;return v.deletePlugin(w)});if(_dr&&_dr.success!==!1)return _dr}catch(_e){}try{if(window.Android&&window.Android.uninstallMarketplacePlugin&&window.Android.uninstallMarketplacePlugin(t.pluginId)){await new Promise(r=>setTimeout(r,250));return{success:!0,message:""}}}catch(_e2){}return{success:!1,message:"Failed to delete plugin"}},listPluginAuthProviders:async()=>({providers:[]}),',
            "deletePlugin_and_authProviders_fallback",
        )
        content = must_replace(
            content,
            'searchMarketplace:async t=>f(v=>v.searchMarketplace(kc(Wja,{query:t.query??"",groupId:t.groupId??"",pageToken:t.pageToken??""}))),getMarketplaceCustomization:async t=>\nf(v=>v.getMarketplaceCustomization(kc(Zja,{id:t.id,includePreview:t.includePreview??!1}))),getMarketplaceBundles:async t=>f(v=>v.getMarketplaceBundles(kc(Vja,{ids:t.ids??[]}))),getMarketplaceFeatured:async()=>f(t=>t.getMarketplaceFeatured(kc(Xja,{}))),getOnboardingPersonas:async()=>f(t=>t.getOnboardingPersonas(kc(Yja,{}))),installCustomization:async t=>f(v=>v.installCustomization(kc($ja,{id:t.id,bundleId:t.bundleId}))),',
            NEW_MP_BLOCK_V3,
            "marketplace_rpcs_v3",
        )
        content = must_replace(
            content,
            'function HX(a,b){return b.find(c=>Mcc(c.installedFrom,a))}',
            'function HX(a,b){return b.find(c=>Mcc(c.installedFrom,a)||(a?.id&&GX(c)===a.id.split("/").pop()))}',
            "HX_match_by_dir_fallback",
        )
        content = must_replace(
            content,
            '["App",{sections:[{title:"General",settings:["keepComputerAwake","runInBackground"]},{advanced:!0,settings:["autoCheckForUpdates"]}]}]]);',
            '["App",{sections:[{title:"General",settings:["keepComputerAwake","runInBackground"]},{advanced:!0,settings:["autoCheckForUpdates"]}]}],["Automations",{sections:[]}]]);',
            "DKb_automations_screen",
        )
        content = must_replace(
            content,
            '{screen:"Customizations"},{screen:"Browser"},{screen:"Developer"},{screen:"Running"},{screen:"Jetski Chat"}]',
            '{screen:"Customizations"},{screen:"Automations"},{screen:"Browser"},{screen:"Developer"},{screen:"Running"},{screen:"Jetski Chat"}]',
            "N7b_screens",
        )
        content = must_replace(
            content,
            'if(!a)return DKb;var b=new Map(DKb);b.delete("Customizations");return b',
            'return DKb',
            "KU_keep_customizations",
        )
        content = must_replace(
            content,
            'a.get("plugins")&&(m=m.filter(n=>n!=="Customizations"));return m',
            'return m',
            "jXb_keep_customizations_in_settings",
        )
        content = must_replace(
            content,
            'var Efc=()=>{var {authorities:a,selectedAuthority:b,setSelectedAuthority:c,selectedGeminiDir:d,selectedConfigDir:f}=KX(),g=rk().get("projectsCustomizations")?.showHeadCustomizationsInMainScreen??!1,h=(0,F.useMemo)(()=>g?["file:///google/src/files/head/depot/"]:[],[g]);return a.length===0?F.createElement(VV,{title:"Customizations"},F.createElement("div",{className:"flex items-center gap-2 text-muted-foreground"},F.createElement(KG,{size:14,className:"text-muted-foreground"}),"Connecting to language server...")):\nF.createElement(Dfc,{key:b,geminiDir:d,configDir:f,workspaceUris:h,tabs:a.map(k=>({id:k.authority,label:k.displayName})),selectedAuthority:b,onSelectAuthority:c})};',
            'var Efc=()=>F.createElement(Vuc,null,F.createElement(gO,null,F.createElement(Csd,{embedded:!0})));',
            "Efc_replace_with_marketplace_Csd",
        )
        content = must_replace(
            content,
            'case "Customizations":return F.createElement(Efc,null);',
            'case "Customizations":return F.createElement(Efc,null);case "Automations":return F.createElement(GLd,{automationPage:!0});',
            "mobile_automations_screen",
        )
        content = must_replace(
            content,
            'F.createElement("div",{style:{display:b==="Customizations"?"block":"none"}},F.createElement(Efc,null))',
            'F.createElement("div",{style:{display:b==="Customizations"?"block":"none"}},F.createElement(Efc,null)),F.createElement("div",{style:{display:b==="Automations"?"block":"none"}},F.createElement(GLd,{automationPage:!0}))',
            "desktop_settings_automations_screen",
        )
        content = must_replace(
            content,
            'c({to:"/",search:l=>{l={...l};delete l.cascadeId;delete l.focused;',
            'c({to:"/",search:l=>{l={...l};delete l.cascadeId;delete l.focused;delete l.settingsOpen;delete l.settingsScreen;delete l.settingsProjectId;delete l.settingsSection;',
            "HR_close_settings",
        )

        # Dual-mode wsd / Csd inside Settings modal and on /customizations route
        old_wsd = (
            'function wsd({tab:a,onSelect:b,disabledReasons:c={}}){var d=F.useId();return F.createElement("nav",{"aria-label":"Customizations views",className:"agy-pill inline-flex items-center h-8 rounded-lg border border-border bg-secondary/20 p-0.5 gap-0.5 select-none","data-testid":"plugins-tabs"},vsd.map(({tab:f,to:g,label:h})=>{var k=f===a,l=c[f];return l!==void 0?(g=`${d}-${f}`,F.createElement(F.Fragment,{key:f},F.createElement("button",{type:"button","aria-disabled":"true","aria-label":`${h}, ${l}`,"data-tooltip-id":g,\n'
            'className:Aj("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary","text-secondary-foreground","opacity-50 !cursor-not-allowed"),"data-testid":`plugins-tab-${f}`},h),F.createElement(dL,{id:g,place:"bottom"},l))):F.createElement(io,{key:f,to:g,activeOptions:{exact:!0},"aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:Aj("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary",\n'
            'k?"bg-secondary text-foreground":"text-secondary-foreground hover:text-foreground"),"data-testid":`plugins-tab-${f}`},h)}))}'
        )
        new_wsd = (
            'function wsd({tab:a,onSelect:b,disabledReasons:c={},inRoute:inR=!0}){var d=F.useId();return F.createElement("nav",{"aria-label":"Customizations views",className:"agy-pill inline-flex items-center h-8 rounded-lg border border-border bg-secondary/20 p-0.5 gap-0.5 select-none","data-testid":"plugins-tabs"},vsd.map(({tab:f,to:g,label:h})=>{var k=f===a,l=c[f];if(l!==void 0){g=`${d}-${f}`;return F.createElement(F.Fragment,{key:f},F.createElement("button",{type:"button","aria-disabled":"true","aria-label":`${h}, ${l}`,"data-tooltip-id":g,className:Aj("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary","text-secondary-foreground","opacity-50 !cursor-not-allowed"),"data-testid":`plugins-tab-${f}`},h),F.createElement(dL,{id:g,place:"bottom"},l))}var cls=Aj("agy-pill inline-flex items-center justify-center h-full px-2 rounded-md shrink-0 whitespace-nowrap no-underline transition-colors cursor-pointer outline-none focus-visible:ring-1 focus-visible:ring-primary",k?"bg-secondary text-foreground":"text-secondary-foreground hover:text-foreground");return inR?F.createElement(io,{key:f,to:g,activeOptions:{exact:!0},"aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:cls,"data-testid":`plugins-tab-${f}`},h):F.createElement("button",{key:f,type:"button","aria-current":k?"page":void 0,onClick:()=>{k||b(f)},className:Aj(cls,"border-none bg-transparent"),"data-testid":`plugins-tab-${f}`},h)}))}'
        )
        content = must_replace(content, old_wsd, new_wsd, "wsd_dual_mode")

        old_Csd = (
            'function Csd({MarkdownRenderer:a}={}){U5("v126");var {q:b}=mo({strict:!1}),c=Vn({select:D=>D.location.pathname}),d=rk().get("customizations"),{marketplace:f}=ijd(),{marketplaceDisabled:g}=eO(),h=f.kind!=="open"||c.startsWith("/customizations/installed")?"installed":"browse";c=d?.pluginSources??"local";var k=N_(),l=c==="remote",[m,n]=(0,F.useState)(()=>b??k.searchQuery),[p,q]=(0,F.useState)(b);p!==b&&(q(b),b!==void 0&&n(b));(0,F.useEffect)(()=>{k.searchQuery=m},[k,m]);d=(d?.rankedMarketplace??!1)&&\n'
            '!l;var [r,t]=(0,F.useState)(()=>k.marketplaceCategory);(0,F.useEffect)(()=>{k.marketplaceCategory=r},[k,r]);c=d?r?.id??"":"";var v=(0,F.useRef)(null),w=(0,F.useCallback)(D=>{t(D);v.current&&(v.current.scrollTop=0)},[]),x=d&&h==="browse",y=F.createElement(usd,{searchQuery:m,onSearchQueryChange:n,placeholder:"Search customizations...",inputTestId:"customizations-search",chips:x&&r?[{id:"category",label:r.label,removeLabel:"Clear category",onRemove:()=>{w(null)},testId:"marketplace-category-chip"}]:\n'
            '[],onInputClick:()=>{},onClearClick:()=>{}}),{logTabToggle:z,logSearch:A}=R4(),B=ZGc(m,800),C=(0,F.useRef)(m);(0,F.useEffect)(()=>{l||B===C.current||(C.current=B)&&A(h,B)},[B,h,l,A]);return F.createElement(Bsd,{searchQuery:l?"":m,category:c,onSelectCategory:d?w:void 0,rankedMarketplace:d,enabled:!g},F.createElement("div",{className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{ref:v,className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},\n'
            'F.createElement("div",{className:"sticky top-0 z-20 bg-background"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 pt-8 pb-4 flex flex-col gap-4"},F.createElement("div",{className:"flex flex-wrap items-center justify-between gap-2 sm:gap-4"},F.createElement("h1",{className:"text-xl font-medium text-foreground select-none sm:px-3 m-0"},"Customizations"),F.createElement("div",{className:"flex items-center gap-4"},f.kind!=="hidden"&&F.createElement(wsd,{tab:h,onSelect:z,disabledReasons:f.kind===\n'
            '"disabled"?{browse:f.reason}:void 0}))),d?F.createElement("div",{className:"flex items-center gap-2"},F.createElement("div",{className:"min-w-0 flex-1"},y),x&&F.createElement(xsd,{category:r,onCategoryChange:w})):y)),F.createElement("div",{className:"max-w-4xl w-full mx-auto px-4 sm:px-8 py-6"},F.createElement($id,{value:m},l?F.createElement(zsd,{tab:h,MarkdownRenderer:a}):F.createElement(Zn,null))))))}'
        )
        new_Csd = (
            'function Csd({MarkdownRenderer:a,embedded:emb=!1}={}){U5("v126");var {q:b}=mo({strict:!1}),c=Vn({select:D=>D.location.pathname}),pMid=F.useContext(Xn),inR=!emb&&pMid!==void 0&&c.startsWith("/customizations"),mdR=a||c5,[locTab,setLocTab]=(0,F.useState)("browse"),[det,setDet]=(0,F.useState)(null),d=rk().get("customizations"),{marketplace:f}=ijd(),{marketplaceDisabled:g}=eO(),h=f.kind!=="open"?"installed":inR?(c.startsWith("/customizations/installed")?"installed":"browse"):locTab;c=d?.pluginSources??"local";var k=N_(),l=c==="remote",[m,n]=(0,F.useState)(()=>b??k.searchQuery),[p,q]=(0,F.useState)(b);p!==b&&(q(b),b!==void 0&&n(b));(0,F.useEffect)(()=>{k.searchQuery=m},[k,m]);'
            '(0,F.useEffect)(()=>{if(!inR){window.__agCustSelect=setDet;window.__agCustTab=setLocTab;return()=>{if(window.__agCustSelect===setDet)window.__agCustSelect=null;if(window.__agCustTab===setLocTab)window.__agCustTab=null}}},[inR]);'
            'd=(d?.rankedMarketplace??!1)&&!l;var [r,t]=(0,F.useState)(()=>k.marketplaceCategory);(0,F.useEffect)(()=>{k.marketplaceCategory=r},[k,r]);c=d?r?.id??"":"";var v=(0,F.useRef)(null),w=(0,F.useCallback)(D=>{t(D);v.current&&(v.current.scrollTop=0)},[]),x=d&&h==="browse",y=F.createElement(usd,{searchQuery:m,onSearchQueryChange:n,placeholder:"Search customizations...",inputTestId:"customizations-search",chips:x&&r?[{id:"category",label:r.label,removeLabel:"Clear category",onRemove:()=>{w(null)},testId:"marketplace-category-chip"}]:[],onInputClick:()=>{},onClearClick:()=>{}}),{logTabToggle:z,logSearch:A}=R4(),B=ZGc(m,800),C=(0,F.useRef)(m);'
            '(0,F.useEffect)(()=>{l||B===C.current||(C.current=B)&&A(h,B)},[B,h,l,A]);var onTab=tb=>{inR||setLocTab(tb);setDet(null);z(tb)};'
            'if(!inR&&det)return F.createElement("div",{"data-agy-embedded-cust":"1",className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 py-4"},F.createElement("button",{type:"button",onClick:()=>setDet(null),className:"mb-4 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground bg-transparent border-none cursor-pointer p-0"},F.createElement(oz,{name:"arrow_back",size:16}),"Customizations"),det.bundleId?F.createElement(Dqd,{bundleId:det.bundleId}):F.createElement(A8c,{installDir:det.installDir,catalogId:det.catalogId,onUninstalled:()=>setDet(null),onDisconnected:()=>setDet(null),MarkdownRenderer:mdR}))));'
            'return F.createElement(Bsd,{searchQuery:l?"":h==="browse"?m:"",category:c,onSelectCategory:d?w:void 0,rankedMarketplace:d,enabled:!g},F.createElement("div",{"data-agy-embedded-cust":inR?void 0:"1",className:"flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"},F.createElement("div",{ref:v,className:"flex-1 overflow-y-auto min-h-0 [scrollbar-gutter:stable]"},F.createElement("div",{className:"sticky top-0 z-20 bg-background"},F.createElement("div",{className:"w-full max-w-4xl mx-auto px-4 sm:px-8 pt-6 pb-4 flex flex-col gap-4"},F.createElement("div",{className:"flex flex-wrap items-center justify-between gap-2 sm:gap-4"},F.createElement("h1",{className:"text-xl font-medium text-foreground select-none sm:px-3 m-0"},"Customizations"),F.createElement("div",{className:"flex items-center gap-4"},f.kind!=="hidden"&&F.createElement(wsd,{tab:h,onSelect:onTab,disabledReasons:f.kind==="disabled"?{browse:f.reason}:void 0,inRoute:inR}))),d?F.createElement("div",{className:"flex items-center gap-2"},F.createElement("div",{className:"min-w-0 flex-1"},y),x&&F.createElement(xsd,{category:r,onCategoryChange:w})):y)),F.createElement("div",{className:"max-w-4xl w-full mx-auto px-4 sm:px-8 py-6"},F.createElement($id,{value:m},l?F.createElement(zsd,{tab:h,MarkdownRenderer:mdR}):inR?F.createElement(Zn,null):(h==="browse"?F.createElement(rsd,{MarkdownRenderer:mdR}):F.createElement($rd,{MarkdownRenderer:mdR})))))))}'
        )
        content = must_replace(content, old_Csd, new_Csd, "Csd_dual_mode")

        content = must_replace(
            content,
            'g=Il(t=>t.newConvoResourceSelector.selectedEnvironmentByProject),h=c.get("currentWorkspace")?.workspaceUri??void 0,k=a||b?.project?.id;a=(0,F.useMemo)(()=>k?d.getProjectStateProvider(k):void 0,[k,d]);a=Ll(a);var l=k?g[k]:void 0',
            'g=Il(t=>t.newConvoResourceSelector?.selectedEnvironmentByProject),h=c.get("currentWorkspace")?.workspaceUri??void 0,k=a||b?.project?.id;a=(0,F.useMemo)(()=>k?d.getProjectStateProvider(k):void 0,[k,d]);a=Ll(a);var l=k&&g?g[k]:void 0',
            "safe_redux_selectedEnvironmentByProject",
        )

        content = must_replace(
            content,
            'return Vn({select:c=>{c=c.matches.find(d=>a.from?a.from===d.routeId:d.id===b);Yn(!((a.shouldThrow??!0)&&!c),`Could not find ${a.from?`an active match from "${a.from}"`:"a nearest match!"}`);if(c!==void 0)return a.select?a.select(c):c},structuralSharing:a.structuralSharing})}',
            'return Vn({select:c=>{c=c.matches.find(d=>a.from?a.from===d.routeId:d.id===b)||c.matches[c.matches.length-1]||{params:{},_strictParams:{},search:{},_strictSearch:{}};if(c!==void 0)return a.select?a.select(c):c},structuralSharing:a.structuralSharing})}',
            "route_match_fallback_outside_outlet",
        )

        content = must_replace(
            content,
            'F.createElement(io,{to:d,params:f,search:g,onClick:m,"aria-label":p,"aria-describedby":y,className:"rounded-sm after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary text-left"}',
            'F.createElement(io,{to:d,params:f,search:g,onClick:ev=>{m?.(ev);if(typeof window!=="undefined"&&window.__agCustSelect&&ev?.currentTarget?.closest?.(\'[data-agy-embedded-cust]\')){ev.preventDefault();window.__agCustSelect({installDir:d==="/customizations/plugins/$pluginId"?f?.pluginId:void 0,catalogId:g?.id||(f?mN(f):void 0)})}},"aria-label":p,"aria-describedby":y,className:"rounded-sm after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary text-left"}',
            "M4_card_detail_in_settings",
        )

        content = must_replace(
            content,
            'F.createElement(io,{to:"/customizations",search:c?{q:b}:void 0,className:g,"data-testid":"marketplace-invitation"},h)',
            'F.createElement(io,{to:"/customizations",search:c?{q:b}:void 0,onClick:ev=>{if(typeof window!=="undefined"&&window.__agCustTab&&ev?.currentTarget?.closest?.(\'[data-agy-embedded-cust]\')){ev.preventDefault();window.__agCustTab("browse")}},className:g,"data-testid":"marketplace-invitation"},h)',
            "browse_in_settings",
        )

        content = must_replace(
            content,
            'var i0=()=>{var {getActiveEditor:a}=(0,F.useContext)(kP),{logEvent:b}=sN(),c=HR();return(0,F.useCallback)((d,f)=>{b("AGENT_MANAGER_HOME");c({project:d,clearProject:f?.clearProject});queueMicrotask(()=>{var g=a();g&&document.hasFocus()&&hB(g)})},[a,b,c])};',
            'var i0=()=>{var {getActiveEditor:a}=(0,F.useContext)(kP),{logEvent:b}=sN(),c=HR(),hideS=ro();return(0,F.useCallback)((d,f)=>{hideS?.();b("AGENT_MANAGER_HOME");c({project:d,clearProject:f?.clearProject});queueMicrotask(()=>{var g=a();g&&document.hasFocus()&&hB(g)})},[a,b,c,hideS])};',
            "i0_close_settings_on_prompt",
        )

        content = must_replace(
            content,
            'RQb=()=>{var a=jo(),b=GQb();return(0,F.useCallback)(c=>{var d=b();a({to:"/sidecars/$sidecarId",params:{sidecarId:c},...(d?{search:d}:{})})},[a,b])}',
            'RQb=()=>{var a=jo(),b=GQb(),hideS=ro();return(0,F.useCallback)(c=>{hideS?.();var d=b();a({to:"/sidecars/$sidecarId",params:{sidecarId:c},...(d?{search:d}:{})})},[a,b,hideS])}',
            "RQb_close_settings",
        )

        content = must_replace(
            content,
            'TQb=()=>{var a=jo(),b=GQb();return(0,F.useCallback)(c=>{var d=b();a({to:"/sidecars/triggers/$triggerId",params:{triggerId:c},...(d?{search:d}:{})})},[a,b])}',
            'TQb=()=>{var a=jo(),b=GQb(),hideS=ro();return(0,F.useCallback)(c=>{hideS?.();var d=b();a({to:"/sidecars/triggers/$triggerId",params:{triggerId:c},...(d?{search:d}:{})})},[a,b,hideS])}',
            "TQb_close_settings",
        )

        content = must_replace(
            content,
            'k=b?g1d(b):"/",l=f(await d(g({initialPath:k,',
            'k=b?g1d(b):"/sdcard",l=f(await d(g({initialPath:k,',
            "default_sdcard_path",
        )

        # 4. Enable Voice Mode, Microphone, Permissions Selector, Orchestrator Model Selection, and touch/menu fixes
        content = must_replace(
            content,
            'inputComponent:{feature:{hideAgentSelectorIfEmpty:!1,hideInSubagentConversation:!1,showPermissionsSelector:!1,disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:f,showModelUsage:!0,showModelSelectorUpgradePrompts:!1,enableFileSystemCategoriesInMentions:!1,\nenableGoogleWorkspaceMentions:!1,enableVoiceRelay:!1,enablePasteTextAsSnippet:!1,enableHelpCommand:!1',
            'inputComponent:{feature:{hideAgentSelectorIfEmpty:!1,hideInSubagentConversation:!1,showPermissionsSelector:!0,disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:!0,showModelUsage:!0,showModelSelectorUpgradePrompts:!1,enableFileSystemCategoriesInMentions:!1,\nenableGoogleWorkspaceMentions:!1,enableVoiceRelay:!0,enablePasteTextAsSnippet:!0,enableHelpCommand:!1',
            "inputComponent_full",
        )
        content = must_replace(
            content,
            '{runtimeGating:{host:[nj.Web.Desktop,\nnj.Electron],customFlag:"enable-permissions-selector"},feature:{showPermissionsSelector:!0}}',
            '{runtimeGating:{customFlag:"enable-permissions-selector"},feature:{showPermissionsSelector:!0}}',
            "showPermissionsSelector_gating",
        )
        content = must_replace(
            content,
            'inputComponent:{feature:{disableInlineCompletion:!0,showInternalModesDropdown:!1,enableMicrophone:!1,enableVoiceRelay:!1},applyAll:',
            'inputComponent:{feature:{disableInlineCompletion:!0,showInternalModesDropdown:!1,showPermissionsSelector:!0,enableMicrophone:!0,enableVoiceRelay:!0},applyAll:',
            "inputComponent_short",
        )
        content = must_replace(
            content,
            'remoteConversationCapabilities:{feature:{fork:!1,conversationMentions:!1,pluginMentions:!1,sideQuestion:!1,subagentMessaging:!1,revealInFileManager:!1,extensions:!1,connectors:!1,terminal:!1,browserSubagent:!1,localPaths:!1,voice:!1}',
            'remoteConversationCapabilities:{feature:{fork:!1,conversationMentions:!1,pluginMentions:!1,sideQuestion:!1,subagentMessaging:!1,revealInFileManager:!1,extensions:!1,connectors:!1,terminal:!0,browserSubagent:!1,localPaths:!1,voice:!0}',
            "remoteConversationCapabilities",
        )
        content = must_replace(
            content,
            'kb=[...(Q9()?["enable-developer-mode"]:[])',
            'kb=["enable-voice-relay","enable-voice-remote","enable-permissions-selector","enable-paste-text-as-snippet","jetski-autonomous-mode","enable-orchestrator-model-selection",...(Q9()?["enable-developer-mode"]:[])',
            "kb_customFlags",
        )
        content = must_replace(
            content,
            'let NC={isAvailable:!1,voiceState:"off",voiceConvId:null,muted:!1,liveLines:IC,speed:1};',
            'let NC={isAvailable:!0,voiceState:"off",voiceConvId:null,muted:!1,liveLines:IC,speed:1};',
            "NC_voice_isAvailable",
        )
        content = must_replace(
            content,
            'some(k=>k.kind==="audioinput");b(h)}else b(!1)',
            'some(k=>k.kind==="audioinput");b(!0)}else b(!0)',
            "hasMicrophone_always_true",
        )
        content = must_replace(
            content,
            'enabled:Uj()?Nj(a,"enable-remote-control-audio-transcription"):Nj(a,"enable-audio-transcription")}',
            'enabled:Th(!0)}',
            "audioTranscription_enabled",
        )
        content = must_replace(
            content,
            'var J=!n&&c;v=(x||v)&&w;w=a&&!c&&!z?.isOn;var I=b??a;a=q==="idle"&&!n&&!D;f=f||l||m||p;l=!!z&&!z.isOn&&\n!f&&!c&&a;',
            'var J=!n&&c;v=!!w;w=a&&!c&&!z?.isOn;var I=b??a;a=q==="idle"&&!D;f=f||l||m||p;l=!!z&&!z.isOn&&\n!f&&!c&&a;',
            "micAndVoice_idle",
        )
        content = must_replace(
            content,
            "Uf=xnd({cascadeId:P,planModel:A?.value,enabled:!Ba&&Sc&&(fa??IU).voice&&(!jb||!!P)})",
            "Uf=xnd({cascadeId:P,planModel:A?.value||1018,enabled:!Ba&&Sc&&(fa??IU).voice&&(!jb||!!P)})",
            "xnd_planModel_fallback",
        )
        content = must_replace(
            content,
            '"shrink-0 whitespace-nowrap @max-[400px]/input-footer:w-7 @max-[400px]/input-footer:justify-center @max-[400px]/input-footer:!p-1.5",I&&"!cursor-not-allowed opacity-50 hover:!bg-transparent")},\nF.createElement(Dkd,{preset:c,className:"@max-[400px]/input-footer:!h-4 @max-[400px]/input-footer:!w-4"}),F.createElement("span",{ref:K,className:"@max-[400px]/input-footer:hidden"},z),!I&&F.createElement(oz,{name:"keyboard_arrow_down",size:14,className:"shrink-0 @max-[400px]/input-footer:hidden"})',
            '"shrink-0 whitespace-nowrap",I&&"!cursor-not-allowed opacity-50 hover:!bg-transparent")},F.createElement(Dkd,{preset:c,className:""}),F.createElement("span",{ref:K,className:""},z),!I&&F.createElement(oz,{name:"keyboard_arrow_down",size:14,className:"shrink-0"})',
            "mobilePermissionsBadge",
        )

        # 5. Touch & Marketplace refresh fixes
        content = must_replace(
            content,
            "Ah=Sg=>{var Gk=Yb.current?.getRootElement();Gk&&document.activeElement===Gk&&!Gk.contains(Sg.target)&&Sg.preventDefault()}",
            'Ah=Sg=>{var Gk=Yb.current?.getRootElement();Gk&&document.activeElement===Gk&&!Gk.contains(Sg.target)&&!(Sg.target instanceof Element&&Sg.target.closest(\'button,[role="button"],[aria-haspopup],[data-testid="project-selector-trigger"],[data-testid="model-selector-trigger"]\'))&&Sg.preventDefault()}',
            "pointerdown_allow_menu_triggers",
        )
        content = must_replace(
            content,
            'return{onPointerDown(x){p.current=x.pointerType},\nonMouseDown(x){var y=p.current,z=x.nativeEvent,A=m.select("open");if(!(x.button!==0||d==="click"||mI(y,!0)&&g)){var B=w(A,x.currentTarget,D=>D==="click"||D==="mousedown");A=eI(z);if(iI(A))v(B,z,A,y);else{var C=x.currentTarget;q.request(()=>{v(B,z,C,y)})}}},onClick(x){if(d!=="mousedown-only"){var y=p.current;if(d==="mousedown"&&y)p.current=void 0;else if(!mI(y,!0)||!g){var z=m.select("open");z=w(z,x.currentTarget,A=>A==="click"||A==="mousedown"||A==="keydown"||A==="keyup");v(z,x.nativeEvent,x.currentTarget,\ny)}}},onKeyDown(){p.current=void 0}}',
            'return{onPointerDown(x){p.current=x.pointerType;p.md=!1},\nonMouseDown(x){var y=p.current,z=x.nativeEvent,A=m.select("open");if(!(x.button!==0||d==="click"||mI(y,!0)&&g)){p.md=!0;var B=w(A,x.currentTarget,D=>D==="click"||D==="mousedown");A=eI(z);if(iI(A))v(B,z,A,y);else{var C=x.currentTarget;q.request(()=>{v(B,z,C,y)})}}},onClick(x){if(d!=="mousedown-only"){var y=p.current;if(d==="mousedown"&&y&&p.md)p.current=void 0,p.md=!1;else if(p.current=void 0,p.md=!1,!mI(y,!0)||!g){var z=m.select("open");z=w(z,x.currentTarget,A=>A==="click"||A==="mousedown"||A==="keydown"||A==="keyup");v(z,x.nativeEvent,x.currentTarget,\ny)}}},onKeyDown(){p.current=void 0;p.md=!1}}',
            "BaseUI_click_fallback_when_mousedown_prevented",
        )
        content = must_replace(
            content,
            "async function L_(a){var b=e,c=e;try{a.isStreaming()?c(await b(a.refreshSkills())):c(await b(a.refresh()))}finally{b()}}",
            "async function L_(a){var b=e,c=e;try{c(await b(a.refresh()))}finally{b()}}",
            "L__always_refresh_plugins_and_skills",
        )

        # 6. Global Root ErrorBoundary (__AgRootEB) above SettingsModal & Router to prevent #root unmount gray screens
        old_root_render = (
            '((w=h)=>{n.render(F.createElement(Exa.Provider,{value:f},F.createElement(OMd,{...t,featureManagerV2:w,routingConfig:m,updateService:g.updateService,fileSystemProviders:g.fileSystemProviders,MermaidDiagramComponent:Mee,WebEffects:g.WebEffects,diagnosticsService:g.diagnosticsService,settingsSyncedState:g.settingsSyncedState})))})();'
        )
        new_root_render = (
            'var __AgRootEB=class extends F.Component{constructor(pr){super(pr);this.state={err:null,retries:0}}static getDerivedStateFromError(er){return{err:er||Error("UI render error")}}componentDidCatch(er,inf){try{console.error("[AGY RootErrorBoundary]",er,inf&&inf.componentStack)}catch(_e){}if(this.state.retries<1){var _s=this;setTimeout(function(){try{if(window.history&&window.location&&window.location.search.indexOf("settingsOpen")!==-1){var _u=new URL(window.location.href);_u.searchParams.delete("settingsOpen");_u.searchParams.delete("settingsScreen");window.history.replaceState(window.history.state,"",_u.pathname+_u.search+_u.hash)}}catch(_e2){}_s.setState(function(st){return{err:null,retries:st.retries+1}})},60)}}render(){if(!this.state.err)return this.props.children;if(this.state.retries<1)return null;var _msg=String(this.state.err&&(this.state.err.message||this.state.err)||"Unexpected UI error");return F.createElement("div",{"data-testid":"agy-root-error-fallback",style:{display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",height:"100vh",width:"100vw",padding:"24px",boxSizing:"border-box",background:"var(--background,#101010)",color:"var(--foreground,#f4f4f5)",fontFamily:"system-ui,-apple-system,sans-serif",textAlign:"center",gap:"12px"}},F.createElement("div",{style:{fontSize:"16px",fontWeight:600}},"Interface recovered from a view error"),F.createElement("div",{style:{fontSize:"12px",opacity:.72,maxWidth:"440px",wordBreak:"break-word"}},_msg),F.createElement("div",{style:{display:"flex",gap:"10px",marginTop:"6px"}},F.createElement("button",{type:"button",onClick:()=>this.setState({err:null}),style:{padding:"8px 14px",borderRadius:"8px",border:"1px solid rgba(128,128,128,0.35)",background:"transparent",color:"inherit",fontSize:"13px",cursor:"pointer"}},"Retry View"),F.createElement("button",{type:"button",onClick:()=>{try{window.location.reload()}catch(_e){}},style:{padding:"8px 14px",borderRadius:"8px",border:"none",background:"#3b82f6",color:"#fff",fontSize:"13px",fontWeight:500,cursor:"pointer"}},"Reload Interface")))}};'
            '((w=h)=>{n.render(F.createElement(__AgRootEB,null,F.createElement(Exa.Provider,{value:f},F.createElement(OMd,{...t,featureManagerV2:w,routingConfig:m,updateService:g.updateService,fileSystemProviders:g.fileSystemProviders,MermaidDiagramComponent:Mee,WebEffects:g.WebEffects,diagnosticsService:g.diagnosticsService,settingsSyncedState:g.settingsSyncedState}))))})();'
        )
        content = must_replace(content, old_root_render, new_root_render, "root_error_boundary")
        content = apply_application_tab_patch(content)

    # Fix 1: Offline conversation access without login screen
    if "/*__agyOfflineAccessBypass*/" not in content:
        print("[web-patch-2.37.1] Applying Offline Conversation Access patch...")
        content = patch_offline_access(content)

    # Fix 2: False-positive "no internet" banner fix
    if "/*__agyOnlineBannerFix*/" not in content:
        print("[web-patch-2.37.1] Applying True Network Connectivity check patch...")
        content = patch_online_banner_fix(content)

    # Fix 3 & Fix 4: Multi-conversation task notifications & silent completion
    if "__agyTaskProgressAlertsInjected_v2" not in content:
        print("[web-patch-2.37.1] Applying Multi-Conversation Tasks & Silent Completion patch...")
        content = patch_task_notifications(content)

    # Fix 5: Lexical cursor jumping before punctuation mark
    if "/*__agyPunctuationCursorFixed*/" not in content:
        print("[web-patch-2.37.1] Applying Lexical Punctuation Cursor Jump fix...")
        content = patch_lexical_punctuation_cursor_fix(content)

    # Backup & Restore custom screen
    if "BackupRestoreScreen" not in content:
        print("[web-patch-2.37.1] Applying BackupRestoreScreen patch...")
        content = patch_backup_restore(content)

    # Notification Settings screen
    if "NotificationSettingsScreen" not in content:
        print("[web-patch-2.37.1] Applying Notification Settings clean screen patch...")
        content = patch_notification_settings_clean(content)

    # Convo switcher & deep linking
    if "window.__agyOpenConversation=" not in content:
        print("[web-patch-2.37.1] Applying Conversation Switcher hook patch...")
        content = patch_convo_switcher(content)

    # Conversation search all
    if "window.Android.searchAllConversations" not in content:
        print("[web-patch-2.37.1] Applying Conversation Search All occurrences patch...")
        content = patch_conversation_search_all(content)

    # Lexical select all
    if "window.__agySelectAllInEditor=" not in content:
        print("[web-patch-2.37.1] Applying Lexical Android Select All helper...")
        content = patch_lexical_android_select_delete(content)

    # Auto-retry on network reconnect (from 59af0c9)
    if "/* AGY AutoRetry Hook */" not in content:
        print("[web-patch-2.37.1] Applying Auto-Retry on network reconnect patch...")
        content = patch_auto_retry_on_internet(content)

    assert "Desktop Mode" not in content, "Desktop Mode must not be present in Android main.js"

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

    print("[web-patch-2.37.1] Successfully patched Android main.js (v2.37.1 + Offline Access + Silent Multi-Notifications + Search + Cursor Fix)!")
    return True


OLD_MP_BLOCK_V3 = ""  # For fresh base files where it is not yet replaced


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "web/main.js"
    if not patch_main(path):
        sys.exit(1)
