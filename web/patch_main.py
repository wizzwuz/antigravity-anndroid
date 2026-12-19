#!/usr/bin/env python3
"""
web/patch_main.py - Dynamic patcher for web/main.js (Antigravity v2.42.0 Android UI).

Applies:
1. Android Bridge theme sync hooks (window.Android.getTheme / setTheme / setThemeByUser).
2. Original PC AuxPane v2 redesign (Search tabs/files/plugins/subagents/artifacts/tasks)
   and the header Overview floating popover button (DOd -> OverviewToggleIconButton) on Mobile & Desktop.
3. Original PC Customizations (Smart Marketplace V3 | Installed + v2.42.0 +Add menu & updates),
   Automations, and Android Application anchor inside Settings -> General (upstream v2.42.0 sectioned settings).
4. Voice Mode, Microphone, Permissions Selector badge, Orchestrator Model Selection, /sdcard default path, and touch/menu fixes.
5. Global Root ErrorBoundary (__AgRootEB) above SettingsModal & Router.
6. Android host sandbox capability check (MMa()) so Android WebView never masquerades as desktop Linux with user namespaces.
7. Lexical composer Arabic/RTL BiDi isolation (agy-lexical-composer).
8. Gemini API Key (BYOK) in Settings -> Models + native Android relaunchApp().
9. Official plugin OAuth flow (listPluginAuthProviders, local loopback redirect, window.Android.openUrl) and PDF.js error unmask.
10. Background WebView notification visibility gate (document.visibilityState === "hidden" || !document.hasFocus()).
- Universal & In-Conversation Search + Jump-to-Highlight + Mobile/Desktop Search HUD
- True Network Connectivity check (isNetworkConnected)
- Native Android Select-All helper in Lexical editor
- Auto-Retry on network reconnect
"""

import os
import re
import sys


def must_replace(content, old, new, label):
    cnt = content.count(old)
    if cnt != 1:
        raise RuntimeError(f"[web-patch-2.42.0] expected count=1 for {label}, got {cnt}")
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
    'searchMarketplace:async z=>{' + LOADER_INIT_V3 + ';'
    'var _SMR=wia.file.messages.find(m=>m.name==="SearchMarketplaceResponse"),'
    '_q=(z.query??"").trim().toLowerCase(),_gid=z.groupId??"",_pt=z.pageToken??"";'
    'var [_cat,_sr]=await Promise.all([window.__agLoadMarketplaceCatalog().catch(()=>null),_gid==="built-for-android"?Promise.resolve(null):n(B=>B.searchMarketplace(Ec(wia,{query:z.query??"",groupId:_gid,pageToken:_pt}))).catch(()=>null)]);'
    'try{var _allCat=(_cat&&_cat.search&&_cat.search.customizations)||[],_allGrps=(_cat&&_cat.search&&_cat.search.groups)||[],_hasLive=!!(_sr&&_sr.customizations&&_sr.customizations.length>0);'
    'if(_pt&&_hasLive){var _natRaw=_allCat.filter(x=>x._androidNative);if(_natRaw.length>0){var _natMsg=Tf(_SMR,{customizations:_natRaw,groups:[]},{ignoreUnknownFields:!0}),_nm=new Map((_natMsg.customizations||[]).map(x=>[x.id,x]));_sr.customizations=_sr.customizations.map(x=>_nm.get(x.id)||x)}return _sr}'
    'var _srcItems=_hasLive?_allCat.filter(x=>x._androidNative):_allCat,_srcGrps=_hasLive?_allGrps.filter(x=>x.id==="built-for-android"||x._androidNative):_allGrps;'
    'if(_gid){var _g=_allGrps.find(x=>x.id===_gid);_srcItems=_g?_srcItems.filter(x=>_g.memberIds&&_g.memberIds.includes(x.id)):[]}'
    'if(_q){_srcItems=_srcItems.filter(x=>(x.displayName||"").toLowerCase().includes(_q)||(x.id||"").toLowerCase().includes(_q)||(x.description||"").toLowerCase().includes(_q))}'
    'var _localMsg=Tf(_SMR,{customizations:_srcItems,groups:_q||_gid?[]:_srcGrps},{ignoreUnknownFields:!0});'
    'if(_hasLive){var _fullNatMsg=Tf(_SMR,{customizations:_allCat.filter(x=>x._androidNative),groups:[]},{ignoreUnknownFields:!0}),_natById=new Map((_fullNatMsg.customizations||[]).map(x=>[x.id,x])),_seen=new Set((_localMsg.customizations||[]).map(x=>x.id)),_merged=(_localMsg.customizations||[]).slice();'
    'for(var _it of _sr.customizations){var _rep=_natById.get(_it.id)||_it;if(!_seen.has(_rep.id)){_seen.add(_rep.id);_merged.push(_rep)}}'
    'var _gSeen=new Set((_localMsg.groups||[]).map(x=>x.id)),_mGrps=_q||_gid?[]:(_localMsg.groups||[]).slice();'
    'if(!_q&&!_gid&&_sr.groups){for(var _gp of _sr.groups){if(!_gSeen.has(_gp.id)){_gSeen.add(_gp.id);_mGrps.push(_gp)}}}'
    '_localMsg.customizations=_merged;_localMsg.groups=_mGrps;_localMsg.nextPageToken=_sr.nextPageToken||""}'
    'return _localMsg}catch(_e2){return _sr||Tf(_SMR,{customizations:[],groups:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceCustomization:async z=>{' + LOADER_INIT_V3 + ';'
    'var _GCR=Dia.file.messages.find(m=>m.name==="GetMarketplaceCustomizationResponse"),'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_localItem=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===z.id),_localDet=(_cat&&_cat.details&&_cat.details[z.id])||(_localItem?{customization:_localItem}:null);'
    'if((_localItem&&_localItem._androidNative)||(_localDet&&_localDet.customization&&_localDet.customization._androidNative)){return Tf(_GCR,_localDet,{ignoreUnknownFields:!0})}'
    'try{var _gr=await n(B=>B.getMarketplaceCustomization(Ec(Dia,{id:z.id,includePreview:z.includePreview??!1})));if(_gr&&_gr.customization)return _gr}catch(_e){}'
    'return Tf(_GCR,_localDet||{},{ignoreUnknownFields:!0})},'
    'getMarketplaceBundles:async z=>{var _GBR=via.file.messages.find(m=>m.name==="GetMarketplaceBundlesResponse");try{return await n(B=>B.getMarketplaceBundles(Ec(via,{ids:z.ids??[]})))}catch(_e){return Tf(_GBR,{bundles:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getMarketplaceFeatured:async()=>{' + LOADER_INIT_V3 + ';'
    'var _GFR=xia.file.messages.find(m=>m.name==="GetMarketplaceFeaturedResponse");'
    'try{var _fr=await n(z=>z.getMarketplaceFeatured(Ec(xia,{})));if(_fr&&_fr.featured&&_fr.featured.length>0)return _fr}catch(_e){}'
    'try{var _cat=await window.__agLoadMarketplaceCatalog();return Tf(_GFR,{featured:((_cat&&_cat.featured)||[]).filter(x=>x.id!=="android-featured-hero"),customizations:(_cat&&_cat.search&&_cat.search.customizations)||[]},{ignoreUnknownFields:!0})}catch(_e2){return Tf(_GFR,{featured:[],customizations:[]},{ignoreUnknownFields:!0})}},'
    'getOnboardingPersonas:async()=>n(z=>z.getOnboardingPersonas(Ec(yia,{}))),'
    'detectExternalAgentMigrations:async()=>n(z=>z.detectExternalAgentMigrations(Ec(zia,{}))),'
    'importExternalAgentMigrations:async z=>n(B=>B.importExternalAgentMigrations(Ec(Aia,{selectedItemIds:z.selectedItemIds,selectedSessionIds:z.selectedSessionIds}))),'
    'getMarketplacePluginUpdates:async z=>n(B=>B.getMarketplacePluginUpdates(Ec(Bia,{}),z?.signal?{signal:z.signal}:void 0)),'
    'dismissMarketplacePluginUpdates:async z=>n(B=>B.dismissMarketplacePluginUpdates(Ec(Cia,{ids:z?.ids??[]}))),'
    'installCustomization:async z=>{' + LOADER_INIT_V3 + ';'
    'var _ICR=Eia.file.messages.find(m=>m.name==="InstallCustomizationResponse"),'
    '_cat=await window.__agLoadMarketplaceCatalog().catch(()=>null),_c=((_cat&&_cat.search&&_cat.search.customizations)||[]).find(x=>x.id===z.id),_pname=(z.id||"").split("/").pop(),_url=(_c&&_c.source&&_c.source.archive&&_c.source.archive.url)||"",_mp=(_c&&_c.marketplace)||"antigravity-plugins-official",_ver=(_c&&_c.version)||"1.0.0",_isNat=!!(_c&&_c._androidNative)||["agy-video-studio","agy-office-studio","agy-device-hub","craft-anything","chrome-devtools-plugin","android-cli-plugin","science"].includes(_pname);'
    'if(_isNat&&window.Android&&window.Android.installMarketplacePlugin){try{var _njr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,z.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return Tf(_ICR,_njr,{ignoreUnknownFields:!0})}catch(_ne){}}'
    'try{var _ir=await n(B=>B.installCustomization(Ec(Eia,{id:z.id,bundleId:z.bundleId,isUpgrade:z.isUpgrade,excludedMemberIds:z.excludedMemberIds??[]})));if(_ir&&_ir.success){try{window.Android&&window.Android.postProcessInstalledPlugin&&window.Android.postProcessInstalledPlugin(_pname)}catch(_pe){}return _ir}}catch(_e){}'
    'try{if(window.Android&&window.Android.installMarketplacePlugin){var _jr=JSON.parse(window.Android.installMarketplacePlugin(_pname,_url,z.id,_mp,_ver));await new Promise(r=>setTimeout(r,350));return Tf(_ICR,_jr,{ignoreUnknownFields:!0})}}catch(_e2){return Tf(_ICR,{success:!1,message:String(_e2)},{ignoreUnknownFields:!0})}'
    'return Tf(_ICR,{success:!1,message:"Marketplace install unavailable"},{ignoreUnknownFields:!0})},'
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
    old_banner = 'var eCe=({isOnline:a})=>{if(a)return null;'
    new_banner = (
        'var eCe=({isOnline:a})=>{/*__agyOnlineBannerFix*/try{'
        'if(typeof window!=="undefined"&&window.Android&&typeof window.Android.isNetworkConnected==="function"&&window.Android.isNetworkConnected())return null'
        '}catch(_e){}if(a)return null;'
    )
    if old_banner in content:
        content = must_replace(content, old_banner, new_banner, "online_banner_fix_v242")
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
    """Integrates Android native searchConversations bridge, jump-to-message, and in-convo search (v2.42.0)."""
    if "window.__agyOpenInConvoSearch=" in content:
        return content

    # 1. In sKd: replace language server search with Android native ConversationSearchHelper
    old_search_call = 'let R=Q(await P(d({query:b,limit:F,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})));'
    new_search_call = (
        'let R;'
        'try{'
        'if(typeof window!=="undefined"&&window.Android&&(typeof window.Android.searchConversations==="function"||typeof window.Android.searchAllConversations==="function")){'
        'var _fn=window.Android.searchConversations||window.Android.searchAllConversations;'
        'var _targetCid=(c&&c.targetCascadeId)||"";'
        'var _raw=_fn.call(window.Android,b,_targetCid),_parsed=JSON.parse(_raw||"[]");'
        'R={results:_parsed,indexStale:!1,diskFull:!1}'
        '}else{'
        'R=Q(await P(d({query:b,limit:F,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})))'
        '}'
        '}catch(_se){'
        'R=Q(await P(d({query:b,limit:F,filters:D||E?{archivedOnly:D||void 0,includeSideQuestions:E||void 0}:void 0,signal:K.signal})))'
        '}'
    )
    content = must_replace(content, old_search_call, new_search_call, "skd_search_conversations")

    # 2. In rKd: unique ID per match occurrence, format label with sender tag and step index
    old_rkd = r'function rKd(a,b){var c=lKd(a.snippetMatchRanges),{snippet:d,matches:f}=mKd(a.snippet,c);(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title.trim().toLowerCase().includes(c)&&(d="",f=void 0);return{type:"basic",item:{id:nKd(a),label:a.title||jKd()'
    new_rkd = (
        'function rKd(a,b){var c=lKd(a.snippetMatchRanges),{snippet:d,matches:f}=mKd(a.snippet,c);'
        r'(c=d.trim().replace(/^\.\.\.|\.\.\.$/g,"").trim())&&a.title&&a.title.trim().toLowerCase().includes(c)&&a.matchedStepIndex===void 0&&(d="",f=void 0);'
        'var _senderTag=a.sender==="user"?"[User] ":(a.sender==="agent"?"[Agent] ":"");'
        'var _stepSuffix=a.matchedStepIndex!==void 0?" \u00b7 Step "+a.matchedStepIndex:"";'
        'var _lbl=_senderTag+(a.title||jKd())+_stepSuffix;'
        'var _uid=a.uniqueId||(a.matchedStepIndex!==void 0?(a.cascadeId+":"+a.matchedStepIndex+":"+(a.startOffset||0)):nKd(a));'
        'return{type:"basic",item:{id:_uid,cascadeId:a.cascadeId,matchedStepIndex:a.matchedStepIndex,snippet:a.snippet,queryMatches:a.snippetMatchRanges,sender:a.sender,matchText:a.matchText,label:_lbl'
    )
    content = must_replace(content, old_rkd, new_rkd, "rkd_unique_item_and_step_label")

    # 3. In selectOrClose: jump to conversation and step with sender and matchText
    old_select_close = 'qa?na.selectAgentThread(qa.id)||\n(ua(qa),ua=oKd(qa.id,na.results),oa(ua??{cascadeId:qa.id})):ua();wa()'
    new_select_close = (
        'if(qa){if(!na.selectAgentThread(qa.id)){ua(qa);'
        'var _ka=oKd(qa.id,na.results);'
        'var _cid=(qa.cascadeId||(_ka&&_ka.cascadeId)||qa.id||"").split(":")[0];'
        'var _step=qa.matchedStepIndex!==void 0?qa.matchedStepIndex:(_ka&&_ka.matchedStepIndex);'
        'var _snip=qa.snippet||(_ka&&_ka.snippet)||"";'
        'var _sender=qa.sender||(_ka&&_ka.sender)||"";'
        'var _matchText=qa.matchText||(_ka&&_ka.matchText)||(b||"").trim();'
        'window.__agPendingConvoJump={cascadeId:_cid,stepIndex:_step,snippet:_snip,sender:_sender,query:_matchText,time:Date.now()};'
        'typeof window.__agTriggerPendingJump==="function"&&window.__agTriggerPendingJump();'
        'oa(_ka??{cascadeId:_cid})}}else{ua()}wa()'
    )
    content = must_replace(content, old_select_close, new_select_close, "selectOrClose_step_jump")

    # 4. In filter menu: add "Only This Conversation" toggle
    old_filter_item = 'H.createElement(lM,{checked:d.includes("scheduled"),onCheckedChange:()=>{f("scheduled");k(!1)}},H.createElement("span",\n{"data-testid":"palette-filter-scheduled"},u))'
    new_filter_item = (
        'H.createElement(lM,{checked:d.includes("scheduled"),onCheckedChange:()=>{f("scheduled");k(!1)}},H.createElement("span",\n{"data-testid":"palette-filter-scheduled"},u)),'
        'H.createElement(lM,{checked:d.includes("current"),onCheckedChange:()=>{f("current");k(!1)}},H.createElement("span",{"data-testid":"palette-filter-current"},"Only This Conversation"))'
    )
    content = must_replace(content, old_filter_item, new_filter_item, "filter_only_current")

    # 5. In sKd() call in Conversations palette: pass targetCascadeId when "current" filter active
    old_skd_call = 'sKd(G,b,{archivedOnly:u,includeSideQuestions:h,limit:y||I?500:50})'
    new_skd_call = 'sKd(G,b,{archivedOnly:u,includeSideQuestions:h,limit:y||I?500:50,targetCascadeId:p.includes("current")?(l.currentCascadeId||""):""})'
    content = must_replace(content, old_skd_call, new_skd_call, "skd_call_target_cascade")

    # 6. Dynamic placeholder
    old_placeholder = 'sa=T.placeholder??ta,'
    new_placeholder = 'sa=p.includes("current")?"Search in this conversation...":(T.placeholder??ta),'
    content = must_replace(content, old_placeholder, new_placeholder, "convo_search_placeholder")

    # 7. Mobile header in-conversation search button
    old_mobile_hdr = '!c&&H.createElement(H.Fragment,null,H.createElement(QQd,{cascadeId:a}),H.createElement(DOd,null)'
    new_mobile_hdr = (
        '!c&&H.createElement(H.Fragment,null,'
        'H.createElement(n3,{iconName:"search",onClick:()=>{window.__agyOpenInConvoSearch?window.__agyOpenInConvoSearch():(m(bh.CONVERSATION_PICKER_OPEN,"sidebar_search_button"),l&&l.executeCommand("openConvoPicker"))},"aria-label":"Search in conversation",dataTestId:"mobile-search-in-conversation",size:"icon-touch"}),'
        'H.createElement(QQd,{cascadeId:a}),H.createElement(DOd,null)'
    )
    content = must_replace(content, old_mobile_hdr, new_mobile_hdr, "mobile_header_in_convo_search")

    # 8. 3-dots menu in QQd: add "Search in conversation"
    old_qqd_menu = 'a&&(hb.push({iconName:"edit",tooltip:Za,\nonClick:va}),'
    new_qqd_menu = (
        'a&&(hb.push({iconName:"search",tooltip:"Search in conversation",onClick:()=>{window.__agyOpenInConvoSearch&&window.__agyOpenInConvoSearch()}}),'
        'hb.push({iconName:"edit",tooltip:Za,\nonClick:va}),'
    )
    content = must_replace(content, old_qqd_menu, new_qqd_menu, "qqd_menu_in_convo_search")

    # 9. Desktop titlebar: add in-conversation search button
    for _hdr_pat, _hdr_lbl in [
        ('T&&H.createElement(QQd,{cascadeId:b,paneId:d})', 'desktop_header_in_convo_search_T'),
        ('U&&H.createElement(QQd,{cascadeId:b,paneId:d})', 'desktop_header_in_convo_search_U'),
    ]:
        _hdr_repl = (
            _hdr_pat.split('&&')[0] + '&&H.createElement(H.Fragment,null,'
            'H.createElement(n3,{iconName:"search",onClick:()=>{window.__agyOpenInConvoSearch&&window.__agyOpenInConvoSearch()},"aria-label":"Search in conversation",dataTestId:"desktop-search-in-conversation"}),'
            + _hdr_pat.split('&&', 1)[1] + ')'
        )
        assert content.count(_hdr_pat) == 2, f"expected 2 for {_hdr_lbl}, got {content.count(_hdr_pat)}"
        content = content.replace(_hdr_pat, _hdr_repl)
        print(f"  [OK] {_hdr_lbl} (2 sites)")

    # 10. In H2d: add data-step-index to user message row
    old_h2d = 'var H2d=({cascadeId:a,userStep:b,userStepIndex:c,sendError:d,stackPosition:f})=>H.createElement("div",{className:"flex w-full flex-row"},'
    new_h2d = 'var H2d=({cascadeId:a,userStep:b,userStepIndex:c,sendError:d,stackPosition:f})=>H.createElement("div",{className:"flex w-full flex-row","data-step-index":c},'
    content = must_replace(content, old_h2d, new_h2d, "h2d_user_step_index_attr")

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

    old_target = 'function $Zb(a){My(()=>ot(ZZb(a),wZb(a)),[a])};'
    new_target = (
        'function $Zb(a){My(()=>ot(ZZb(a),wZb(a)),[a])};'
        'if(typeof window!=="undefined")window.__agySelectAllInEditor=function(){try{'
        'var el=document.activeElement;'
        'var ed=el&&(el.__lexicalEditor||(el.closest&&el.closest(\'[contenteditable="true"]\')&&el.closest(\'[contenteditable="true"]\').__lexicalEditor));'
        'if(!ed){var bx=document.getElementById("antigravity.agentSidePanelInputBox");var ce=bx&&bx.querySelector(\'[contenteditable="true"]\');ed=ce&&ce.__lexicalEditor;}'
        'if(!ed)return!1;'
        'ed.update(function(){var r=yt();r.select(0,Ms(r));},{discrete:!0});'
        'return!0;}catch(_){return!1;}};'
    )
    if old_target in content:
        content = must_replace(content, old_target, new_target, "lexical_expose_select_all_helper_v241")
    return content


def apply_application_tab_patch(content):
    content = must_replace(
        content,
        'Shortcuts:cW,Voice:cW,Import:cW,App:{feature:{visible:!1},applyFirst:[{runtimeGating:{host:[ej.Electron,ej.Web.Desktop.RemoteControl,ej.Web.Mobile.RemoteControl]},feature:{visible:!0}}],important:[bW]}}',
        'Shortcuts:cW,Voice:cW,Import:cW,App:{feature:{visible:!0}}}',
        "App_visible_feature",
    )
    content = must_replace(
        content,
        'KLc={App:{feature:{visible:!1}}}',
        'KLc={App:{feature:{visible:!0}}}',
        "KLc_App_visible",
    )
    # In v2.42.0 upstream merged App settings into General (Vyd). Mount Android anchor unconditionally above App section.
    content = must_replace(
        content,
        'H.createElement(c2,{screen:"General"}),f&&H.createElement(H.Fragment,null,H.createElement(c2,{screen:"App"}),H.createElement(Jyd,null))',
        'H.createElement(c2,{screen:"General"}),H.createElement("div",{id:"agy-application-settings-anchor",className:"flex flex-col gap-8 w-full"}),f&&H.createElement(H.Fragment,null,H.createElement(c2,{screen:"App"}),H.createElement(Jyd,null))',
        "application_settings_anchor",
    )
    content = must_replace(
        content,
        'var Lvd=({title:a})=>{var b=Jd().core.notificationService,c=(0,H.useCallback)(async()=>{var k=e,l=e;try{l(await k(b.openPreferences()))}finally{k()}},[b])',
        'var Lvd=({title:a})=>{var b=Jd().core.notificationService,c=(0,H.useCallback)(async()=>{try{if(window.Android&&typeof window.Android.openAppSettings==="function"){window.Android.openAppSettings();return}}catch(_e){}var k=e,l=e;try{l(await k(b.openPreferences()))}finally{k()}},[b])',
        "app_notifications_android_settings",
    )
    return content


def apply_android_sandbox_capability_patch(content):
    return must_replace(
        content,
        "MMa=()=>Iqa()?!1:Ts()||JMa()||LMa()",
        'MMa=()=>Iqa()||typeof window!=="undefined"&&window.Android||typeof navigator!=="undefined"&&navigator.userAgent.toLowerCase().includes("android")?!1:Ts()||JMa()||LMa()',
        "MMa_android_sandbox_unsupported",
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
        'geminiApiKeys:{feature:{enabled:!1},applyAll:[{runtimeGating:{host:[ej.Electron]},\nfeature:{enabled:!0}}],important:[{runtimeGating:{customFlag:"cli-hosted-session"},feature:null}]}',
        'geminiApiKeys:{feature:{enabled:!0},important:[{runtimeGating:{customFlag:"cli-hosted-session"},feature:null}]}',
        "geminiApiKeys_enabled",
    )
    content = must_replace(
        content,
        'function Ytd({isActive:a,flushDraftRef:b}){var c=Jn(),d=zC(),{logEvent:f}=VK(),g=SK().product.nameShort,h=qk().get("electronNativeFeature")?.relaunchApp,',
        'function Ytd({isActive:a,flushDraftRef:b}){var c=Jn(),d=zC(),{logEvent:f}=VK(),g=SK().product.nameShort,h=qk().get("electronNativeFeature")?.relaunchApp??(typeof window!=="undefined"&&window.Android&&typeof window.Android.relaunchApp==="function"?()=>Promise.resolve(window.Android.relaunchApp()):void 0),',
        "Ytd_android_relaunchApp",
    )
    return content


def apply_plugin_oauth_and_pdf_patch(content):
    content = must_replace(
        content,
        'function $Ee(a){wm(window,a,"_blank","noopener,noreferrer")}',
        'function $Ee(a){try{if(typeof a==="string"&&/^https?:\\/\\//i.test(a)&&typeof window!=="undefined"&&window.Android&&typeof window.Android.openUrl==="function"){window.Android.openUrl(a);return}}catch(_e){}wm(window,a,"_blank","noopener,noreferrer")}',
        "$Ee_android_openUrl",
    )
    content = must_replace(
        content,
        'function Mo(a){typeof window!=="undefined"&&wm(window,a,"_blank","noopener,noreferrer")}',
        'function Mo(a){if(typeof window!=="undefined"){try{if(typeof a==="string"&&/^https?:\\/\\//i.test(a)&&window.Android&&typeof window.Android.openUrl==="function"){window.Android.openUrl(a);return}}catch(_e){}wm(window,a,"_blank","noopener,noreferrer")}}',
        "Mo_android_openUrl",
    )
    content = must_replace(
        content,
        'function lTc(a){a=a?.host;return a!==void 0&&(fj(ej.Web,a)||fj(ej.Extension.Cider,a))?2:1}',
        'function lTc(a){if(typeof window!=="undefined"&&window.Android)return 1;a=a?.host;return a!==void 0&&(fj(ej.Web,a)||fj(ej.Extension.Cider,a))?2:1}',
        "lTc_android_local_oauth_redirect",
    )
    content = must_replace(
        content,
        "function Qcf({viewerRef:a,state:b,defaultFitMode:c,documentKey:d,setActiveFitMode:f,setIsInitialFitPending:g}){var h=(0,H.useRef)(null);(0,H.useEffect)(()=>{var k=",
        "function Qcf({viewerRef:a,state:b,defaultFitMode:c,documentKey:d,setActiveFitMode:f,setIsInitialFitPending:g}){var h=(0,H.useRef)(null);(0,H.useEffect)(()=>{if(b?.error){g(!1);return}var k=",
        "Qcf_pdf_error_unmask",
    )
    return content


def apply_notification_visibility_patch(content):
    # Android WebView can keep DOM focus after its activity moves to the background.
    return must_replace(
        content,
        'else if(typeof document==="undefined"||!document.hasFocus()){try{var g=new Notification(a.title',
        'else if(typeof document==="undefined"||document.visibilityState==="hidden"||!document.hasFocus()){try{var g=new Notification(a.title',
        "notification_visibility",
    )


def patch_main(file_path):
    if not os.path.isfile(file_path):
        print(f"[web-patch-2.42.0] file not found: {file_path}", file=sys.stderr)
        return False

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    _v242_base_applied = (
        "Android.getTheme" in content
        and "__agMpSmartV3" in content
        and "__AgRootEB" in content
        and "agy-application-settings-anchor" in content
        and "H.createElement(DOd,null),r!==void 0" in content
        and 'userAgent.toLowerCase().includes("android")?!1:Ts()' in content
        and 'case "Automations":return H.createElement(tEe,null);' in content
        and 'H.createElement("div",{style:{display:c==="Automations"?"block":"none",paddingRight:"2.5rem"}},H.createElement(tEe,null))' in content
        and "agy-lexical-composer" in content
        and 'geminiApiKeys:{feature:{enabled:!0}' in content
        and "window.Android.relaunchApp" in content
        and "window.Android.openUrl" in content
        and "if(b?.error){g(!1);return}" in content
        and 'document.visibilityState==="hidden"||!document.hasFocus()' in content
        and 'case "Automations":return"schedule";' in content
        and 'paddingRight:"2.75rem"' in content
    )
    if _v242_base_applied and "window.__agyOpenInConvoSearch=" in content and "/*__agyOnlineBannerFix*/" in content and "window.__agySelectAllInEditor=" in content and "/* AGY AutoRetry Hook */" in content:
        print("[web-patch-2.42.0] main.js already patched (v2.42.0 + Search + OnlineBanner + SelectAll + AutoRetry)")
        return True

    if not _v242_base_applied:
        print("[web-patch-2.42.0] Warning: base v2.42.0 markers not all present; skipping base re-patch")

    content = patch_online_banner_fix(content)
    content = patch_conversation_search_all(content)
    content = patch_lexical_android_select_delete(content)
    content = patch_auto_retry_on_internet(content)

    assert "Desktop Mode" not in content, "Desktop Mode must not be present in Android main.js"

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

    print("[web-patch-2.42.0] Successfully patched Android main.js (v2.42.0 + Search + OnlineBanner + SelectAll + AutoRetry)!")
    return True


OLD_MP_BLOCK_V3 = ""  # For fresh base files where it is not yet replaced


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "web/main.js"
    if not patch_main(path):
        sys.exit(1)
