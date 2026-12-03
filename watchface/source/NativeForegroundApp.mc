import Toybox.Time;
import Toybox.Lang;
import Toybox.WatchUi;
import Toybox.System;
import Toybox.Background;
(:extendedCode, :typecheck(false))
module NativeForegroundApp {
    function traceWake(stage){try{var now=Time.now().value();var registered=Background.getTemporalEventRegisteredTime();var last=Background.getLastTemporalEventTime();System.println("SF_WAKE "+stage+" build="+NativeVersion.BUILD+" id="+NativeVersion.ID+" now="+now+" registered="+(registered==null?"none":registered.value())+" last="+(last==null?"none":last.value()));}catch(ignore){System.println("SF_WAKE status_unavailable");}}
    function initial(app) as [WatchUi.WatchFace] {
        app.view=app.createView();
        try{app.view.setSettings(app.initialSettings());}catch(e){}app.view.bootstrapPending=true;app.view.pendingLoader=app;return [app.view as WatchUi.WatchFace];
    }
    function display(app,cache){
        if(app.view==null){return;}var now=app.currentUtc();var rebound=cache.packet==null||app.view.packet!=cache.packet||cache.packet.document.hasKey("dictionaries")||app.view.context!=cache.packet.presentation;
        if(rebound){app.view.setPacket(cache.packet);if(cache.packet!=null&&app.view.context!=null){var scene=app.view.context;app.traceMessage("SF_FG accepted launch="+scene.launchId+" point="+scene.point+" target="+scene.displayTarget);}}
        if(cache.packet!=null){
            // A saved queue is merged when the packet is rebound. Reopening it
            // on every wake retains a second full queue beside decoded artwork.
            if(rebound){try{var owner=cache.packet.document["publisher"]["instance"];var saved=new NativeUpcomingCache(cache.store,cache.base,owner).load();app.view.mergeSaved(saved,now,cache.packet.terminalUpdates);}catch(e){}}
            if(app.view.context==cache.packet.presentation){app.view.setAssetCache(new NativeRenderSource(cache.store,cache.base,cache.packet.bridge));}
        }LaunchReminderForeground.publishQueue(cache,now,app.view.queueSnapshots());
        // Background uses this compact source-bound result rather than treating
        // an unvalidated commit marker as an accepted schedule.
        try{var accepted=cache.packet!=null;var prior=cache.store.read("sf.transfer.ready");if(!(prior instanceof Dictionary)||!(prior["base"] instanceof String)||!prior["base"].equals(cache.base)||prior["accepted"]!=accepted){cache.store.write("sf.transfer.ready",{"base"=>cache.base,"accepted"=>accepted});}}catch(e){}
    }
    // A complete response that failed its durable commit may be delivered by
    // the OS to a currently visible foreground. It never moves the slot pointer.
    function receiveVolatile(app,data,displayObserved){
        var url=app.createForegroundTransfer(app.feedUrl(),null).base;
        if(!(data["base"] instanceof String)||!data["base"].equals(url)){return;}
        var value=data["volatileSnapshot"];
        if(!(value instanceof Array)||value.size()!=7||value[0]!=1||!(value[1] instanceof Dictionary)){return;}
        var publisher=value[1];var generation=publisher["generation"];
        if(!(generation instanceof Number||generation instanceof Long)||!(publisher["instance"] instanceof String)||!(publisher["selectionValidatedUtc"] instanceof Number||publisher["selectionValidatedUtc"] instanceof Long)){return;}
        var selected=bindSource(app,url);
        if(!selected.queueVolatile(value)){return;}
        app.failedToken=null;app.failedAt=null;
        if(displayObserved&&app.view!=null&&app.view.canAcceptBackground()){flushVolatile(app,selected);}
    }
    function flushVolatile(app,selected){
        var value=selected.takeVolatile();if(value==null){return;}
        // Stale callbacks were refused by the cache before any visual cancel.
        app.view.beginAdmission();
        try{var packet=new NativeTrustedPacket(value);if(selected.acceptVolatile(packet)){app.view.setPacket(packet);}}
        finally{app.view.admissionPending=false;app.view.resumeAfterAdmission();}
        app.requestForegroundFrame();
    }
    function savePlan(cache,view){
        var targets=[];var scenes=view.queueSnapshots();for(var i=0;i<scenes.size();i+=1){var value=scenes[i].orderingUtc;if(value!=null&&targets.indexOf(value)<0){targets.add(value);}}
        var marker=new NativeTrustedStore(cache.store,cache.base).marker();var sequence=marker==null?null:marker["sequence"];var old=cache.store.read("sf.transfer.plan:"+cache.base);if(old instanceof Dictionary&&old["sequence"]==sequence&&old["base"] instanceof String&&old["base"].equals(cache.base)&&nativeSame(old["targets"],targets)){return;}cache.store.write("sf.transfer.plan:"+cache.base,{"base"=>cache.base,"sequence"=>sequence,"targets"=>targets});
    }
    // Source selection has one owner for settings and reload. Rebinding drops
    // old-scene identity before any new-source work can be presented.
    function bindSource(app,url){
        var selected=app.feed;
        if(!(selected instanceof NativeCache)||!selected.base.equals(url)){
            if(app.view!=null){app.view.releaseRenderer();app.view.setPacket(null);app.view.resetRollover();}
            selected=app.createCache(url);app.feed=selected;app.trustedToken=null;app.failedToken=null;app.failedAt=null;
        }
        return selected;
    }
    // The background service publishes one complete projected snapshot. Read
    // the pointer first; a later wake with the same pointer need not allocate a
    // second scene or disturb a running optional artwork job.
    function shouldAdmit(app,marker,now){
        var sequence=marker instanceof Dictionary?marker["sequence"]:null;
        if(!(sequence instanceof Number||sequence instanceof Long)){return false;}
        if(sequence==app.trustedToken){
            // A repaired corrupt pointer can reuse a numeric token. A newer
            // accepted-source publisher still needs normal snapshot admission.
            var floor=app.feed==null?null:app.feed.publisherFloor;
            if(floor==null||!nativePublisherNewer(marker["publisher"],floor,false)){return false;}
        }
        var failed=app.failedAt;
        return sequence!=app.failedToken||failed==null||now<failed||now-failed>=300;
    }
    function reload(app) {
        var url=app.createForegroundTransfer(app.feedUrl(),null).base;var now=app.currentUtc();var selected=bindSource(app,url);
        if(app.view!=null&&app.view.canAcceptBackground()&&selected.pendingVolatile!=null){flushVolatile(app,selected);}
        var disk=new NativeTrustedStore(selected.store,url);var marker=disk.marker();var sequence=marker instanceof Dictionary&&marker["base"] instanceof String&&marker["base"].equals(url)?marker["sequence"]:null;
        if(app.view!=null&&shouldAdmit(app,marker,now)){
            if(selected.packet!=null&&selected.ramState!=selected.VOLATILE){try{new NativeUpcomingCache(selected.store,url,selected.packet.document["publisher"]["instance"]).save(app.view.queueSnapshots());}catch(e){app.traceMessage("SF_FG queue_save_error");}}
            app.view.beginAdmission();if(selected.ramState!=selected.VOLATILE){selected.packet=null;}
            try{
                var value=disk.loadMarker(marker);
                if(value!=null){var incoming=new NativeTrustedPacket(value);value=null;if(selected.acceptDurable(incoming)){app.view.admissionPending=false;display(app,selected);savePlan(selected,app.view);}
                    app.trustedToken=sequence;app.failedToken=null;app.failedAt=null;}else{app.failedToken=sequence;app.failedAt=now;}
            }catch(e){app.failedToken=sequence;app.failedAt=now;app.traceMessage("SF_FG snapshot_error");}
            app.view.admissionPending=false;app.view.resumeAfterAdmission();
        }else if(selected.packet!=null){if(selected.ramState!=selected.VOLATILE){display(app,selected);savePlan(selected,app.view);}else if(app.view.packet!=selected.packet){app.view.setPacket(selected.packet);}}
        if(app.view!=null&&app.view.canForegroundWork()){app.view.prepareVisual();}
        var transfer=app.createForegroundTransfer(selected.base,selected.store);transfer.load();app.armForeground(transfer,now);
    }
}
