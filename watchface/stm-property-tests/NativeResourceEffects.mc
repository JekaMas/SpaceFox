import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Test;
import Toybox.Timer;
import Toybox.WatchUi;

// Only external ports are replaced. Layout, drawing, locale restoration,
// provider lease ownership and the complete SFR build remain production code.
(:test,:typecheck(false)) class ResourceFontPort extends LocalePresentation {
    var failSize=0;
    var returnNull=false;
    function vectorFont(faces,size) {
        if(size==failSize){if(returnNull){return null;}throw new Lang.InvalidValueException("font allocation denied");}
        return LocalePresentation.vectorFont(faces,size);
    }
}
(:test,:typecheck(false)) class ResourceFieldPort extends PbtSelectedFields {
    var callback=null;
    function initialize(){PbtSelectedFields.initialize();}
    function start(slots,onChange){callback=onChange;SelectedFields.start(slots,onChange);}
    function notify(slot){callback.invoke(new Toybox.Complications.Id(fakeApi.kinds[slot]));}
}
(:test,:typecheck(false)) class ResourceView extends SpaceFoxView {
    var clock;
    var mode=System.DISPLAY_MODE_HIGH_POWER;
    var timers=[];
    var heap=1000000;
    var failedResource=null;
    function initialize(){clock=new PbtClock();SpaceFoxView.initialize(clock,new ScheduleState(null,"empty"));}
    function createPresentation() as LocalePresentation {return new ResourceFontPort();}
    function deviceMode() as System.DisplayMode {return mode;}
    function newViewTimer() as Timer.Timer {var timer=new PbtTimer();timers.add(timer);return timer;}
    function requestFrame() as Void {}
    function logMode() as Void {}
    function optionalHeapFree(){return heap;}
    function viewResource(id) {if(id==failedResource){throw new Lang.InvalidValueException("view resource unavailable");}return SpaceFoxView.viewResource(id);}
}
(:test,:typecheck(false)) function resourceAssertFacts(view) {
    Test.assert(view.context!=null);
    Test.assert(view.context.launchId.equals("ll2:launch:e0a11eb1-0bda-4872-b36b-140247fd5c60"));
    Test.assert(view.context.point!=null&&view.context.displayTarget==1795042200l);
    Test.assert(view.snapshot().countdown.find("T-")==0);
}
(:test,:typecheck(false)) function realLowFontFailureReleasesAndRecovers(logger) {
    var view=new ResourceView();
    view.setPacket(new NativeTrustedPacket(WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"]));
    view.onShow();
    view.onUpdate(new MenuDraw());
    Test.assert(view.renderer!=null&&view.layoutReady);
    var fonts=view.presentation as ResourceFontPort;
    fonts.failSize=51;
    view.mode=System.DISPLAY_MODE_LOW_POWER;
    view.onEnterSleep();
    Test.assert(view.renderer==null);
    view.mode=System.DISPLAY_MODE_OFF;
    view.syncDisplayMode(view.mode);
    Test.assertMessage(fonts.aodContextFont==null&&fonts.aodBatteryFont==null,"OFF releases partial LOW font acquisition after renderer failure");
    resourceAssertFacts(view);
    fonts.failSize=0;
    view.mode=System.DISPLAY_MODE_LOW_POWER;
    view.onUpdate(new MenuDraw());
    view.onUpdate(new MenuDraw());
    Test.assert(view.lastLowFrameMinute()!=null);
    Test.assert(fonts.aodContextFont==null&&fonts.aodBatteryFont==null);
    view.mode=System.DISPLAY_MODE_HIGH_POWER;
    view.onExitSleep();
    view.onUpdate(new MenuDraw());
    Test.assert(view.renderer!=null&&view.layoutReady);
    resourceAssertFacts(view);
    view.onHide();
    Test.assert(view.renderer==null&&fonts.label==null&&fonts.dictionary==null);
    logger.debug("REAL_LOW_FONT partial_acquisition OFF_release cold_LOW_retry wake_HIGH facts_retained=true");
    return true;
}

(:test,:typecheck(false)) function realFontAndColdLowFailuresRecover(logger) {
    var sizes=[26,22,36,46,47,51];
    for(var mode=0;mode<2;mode+=1){
        for(var i=0;i<sizes.size();i+=1){
            var view=new ResourceView();var fonts=view.presentation as ResourceFontPort;
            view.setPacket(new NativeTrustedPacket(WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"]));
            fonts.suspend();fonts.failSize=sizes[i];fonts.returnNull=mode==1;
            view.mode=i<4?System.DISPLAY_MODE_HIGH_POWER:System.DISPLAY_MODE_LOW_POWER;
            view.onShow();view.onUpdate(new MenuDraw());
            if(i<4){Test.assert(view.renderer==null&&fonts.label==null&&fonts.count==null&&fonts.dictionary==null);}
            else{Test.assert(view.lastLowFrameMinute()==null&&fonts.aodContextFont==null&&fonts.aodBatteryFont==null);}
            resourceAssertFacts(view);
            fonts.failSize=0;view.onUpdate(new MenuDraw());view.onUpdate(new MenuDraw());
            Test.assert(i<4?view.renderer!=null:view.lastLowFrameMinute()!=null);
            view.onHide();Test.assert(fonts.label==null&&fonts.aodContextFont==null&&fonts.aodBatteryFont==null);
        }
    }
    var low=new ResourceView();low.mode=System.DISPLAY_MODE_LOW_POWER;low.failedResource=Rez.Fonts.Aod40;
    low.onShow();low.onUpdate(new MenuDraw());Test.assert(low.lastLowFrameMinute()==null);
    low.failedResource=null;low.onUpdate(new MenuDraw());low.onUpdate(new MenuDraw());Test.assert(low.lastLowFrameMinute()!=null);low.onHide();
    var resources=[Rez.Drawables.LaunchMarker,Rez.Fonts.Time80,Rez.Fonts.Metric32,
                   Rez.Drawables.Metric_steps,Rez.Drawables.Metric_energy,
                   Rez.Drawables.Metric_heart,Rez.Drawables.Metric_stress];
    for(var i=0;i<resources.size();i+=1){
        var view=new ResourceLoadFailureView();
        view.setPacket(new NativeTrustedPacket(WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"]));
        ResourceLoadFailure.resource=resources[i];
        view.onShow();var refused=new MenuDraw();view.onUpdate(refused);
        Test.assertMessage(view.renderer==null&&refused.clears==0,"mandatory resource refusal preserves the prior frame");
        resourceAssertFacts(view);
        ResourceLoadFailure.resource=null;var healthy=new ResourceLoadDraw();view.onUpdate(healthy);
        Test.assertMessage(view.renderer!=null&&healthy.clock&&view.renderer.icons.size()==4,"mandatory resource recovery paints clock and owns four icons phase="+i);
        view.onHide();Test.assert(view.renderer==null&&view.presentation.label==null);
    }
    logger.debug("REAL_FONT_FAILURES null_and_throw=12 mandatory_resource_loads=7 cold_LOW_bitmap_font_retry=true all_refs_released=true");
    return true;
}
(:typecheck(false)) module ResourceLoadFailure {var resource=null;}
(:test,:typecheck(false)) class ResourceLoadDraw extends MenuDraw {
    var clock=false;
    function initialize(){MenuDraw.initialize();}
    function drawText(x,y,font,value,flags){
        if(y==109&&value.equals("08:25")){clock=true;}
        MenuDraw.drawText(x,y,font,value,flags);
    }
}
(:test,:typecheck(false)) class ResourceLoadFailureRenderer extends SceneRenderer {
    function initialize(owner){SceneRenderer.initialize(owner);}
    function load(id){
        if(id==ResourceLoadFailure.resource){throw new Lang.InvalidValueException("mandatory resource unavailable");}
        return SceneRenderer.load(id);
    }
}
(:test,:typecheck(false)) class ResourceLoadFailureView extends ResourceView {
    function initialize(){ResourceView.initialize();}
    function createSceneRenderer() as SceneRenderer {return new ResourceLoadFailureRenderer(presentation);}
}
(:test,:typecheck(false)) function realViewFieldCallbacksAndStop(logger) {
    var view=new ResourceView();
    var fields=new ResourceFieldPort();
    fields.fakeApi.kinds=[2,3,6,7];
    fields.fakeApi.values=[11,22,"third","fourth"];
    view.selectedFields=fields;
    view.fitness.selectedFields=fields;
    view.setSettings(new SceneSettings({"Field1"=>6,"Field2"=>6,"Field3"=>6,"Field4"=>6}));
    view.setPacket(new NativeTrustedPacket(WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"]));
    view.onShow();view.onUpdate(new MenuDraw());
    view.timers[view.timers.size()-1].fire();
    Test.assert(fields.subscribed.size()==4&&fields.callbackRegistered);
    var expected=["101","102","third updated","fourth updated"];
    for(var i=0;i<4;i+=1){
        fields.fakeApi.values[i]=i<2?101+i:expected[i];
        fields.notify(i);
        Test.assertMessage(fields.display("custom"+(i+1)).equals(expected[i]),"actual callback updates selected slot");
        view.onUpdate(new MenuDraw());
        Test.assert(view.renderer!=null&&view.renderer.selectedFields==fields);
    }
    var late=fields.callback;
    view.releaseForSettings();
    Test.assert(!fields.active()&&fields.changeCallback==null&&fields.subscribed.size()==0);
    Test.assert(view.renderer==null&&view.presentation.label==null);
    var reads=fields.fakeApi.gets;
    late.invoke(new Toybox.Complications.Id(2));
    view.onUpdate(new MenuDraw());
    Test.assert(fields.fakeApi.gets==reads&&view.renderer==null);
    view.onShow();view.onUpdate(new MenuDraw());
    Test.assert(view.renderer!=null&&fields.display("custom1").equals("101"));
    view.timers[view.timers.size()-1].fire();
    view.mode=System.DISPLAY_MODE_LOW_POWER;view.onEnterSleep();
    Test.assert(!fields.active()&&fields.changeCallback==null);
    view.onUpdate(new MenuDraw());
    view.mode=System.DISPLAY_MODE_OFF;view.syncDisplayMode(view.mode);
    reads=fields.fakeApi.gets;late.invoke(new Toybox.Complications.Id(2));
    Test.assert(fields.fakeApi.gets==reads);
    view.mode=System.DISPLAY_MODE_HIGH_POWER;view.onExitSleep();view.onUpdate(new MenuDraw());
    var app=new SpaceFoxApp();app.view=view;app.onStop(null);
    Test.assert(app.view==null&&view.pendingLoader==null&&view.renderer==null);
    Test.assert(!fields.active()&&fields.changeCallback==null&&fields.pendingReleases.size()==0);
    for(var i=0;i<view.timers.size();i+=1){Test.assert(view.timers[i].callback==null);}
    resourceAssertFacts(view);
    logger.debug("REAL_VIEW_FIELDS slots=4 callback_menu_LOW_OFF_wake_stop=true native_fonts_bitmaps=true");
    return true;
}

(:test,:typecheck(false)) class ResourceAssetStore extends PbtMemoryStore {
    var failAt=0;
    var objectReads=0;
    var failure=0;
    function read(key){
        if(key.find("sf.obj.")==0){
            objectReads+=1;
            if(objectReads==failAt){
                if(failure==0){return null;}
                if(failure==1){throw new Lang.InvalidValueException("object read denied");}
                return "truncated";
            }
        }
        return PbtMemoryStore.read(key);
    }
}
(:test,:typecheck(false)) function resourceInstall(fixture,store) {
    var packet=new NativeTrustedPacket(fixture["payload"]);
    var batch=new NativeBatch(store,"https://resources.test");
    Test.assert(batch.select(packet.bridge));
    var ref=batch.next();var count=0;
    while(ref!=null){
        Test.assert(batch.immutable.put(ref,fixture["objects"][ref["sha256"]]));
        count+=1;Test.assert(count<=9);ref=batch.next();
    }
    Test.assert(count==9&&batch.state==batch.COMPLETE);
    return packet;
}
(:test,:typecheck(false)) function resourceBuildView(fixture,store) {
    var packet=resourceInstall(fixture,store);
    var view=new ResourceView();view.setPacket(packet);view.onShow();view.onUpdate(new MenuDraw());
    view.setAssetCache(new NativeRenderSource(store,"https://resources.test",packet.bridge));
    view.prepareVisual();return view;
}
(:test,:typecheck(false)) function resourceFinishBuild(view) {
    var steps=0;
    while(view.sceneLifecycle.pending()){
        view.sfrStep();steps+=1;Test.assertMessage(steps<2000,"complete production build has bounded callback count");
    }
    return steps;
}
(:test,:typecheck(false)) function realAssetBuildReadFaultsAndRecovery(logger) {
    var fixture=WatchUi.loadResource(Rez.JsonData.NativeResourceFixture);
    var controlStore=new ResourceAssetStore();var control=resourceBuildView(fixture,controlStore);
    controlStore.objectReads=0;var steps=resourceFinishBuild(control);var reads=controlStore.objectReads;
    Test.assertMessage(control.downloaded instanceof NativeSfrRenderer,"complete production builder transfers renderer");
    var result=control.downloaded as NativeSfrRenderer;
    Test.assert(result.bitmap!=null&&result.mapBitmap!=null&&result.siteCountryBitmap!=null);
    Test.assert(result.bitmap.getWidth()==54&&result.bitmap.getHeight()==124);
    Test.assert(result.mapBitmap.getWidth()==390&&result.mapBitmap.getHeight()==390);
    Test.assert(control.renderer.downloaded==result&&control.sfrBuild==null&&control.sfrTimer==null);
    Test.assert(controlStore.read("sf.raster.active")["selectionHash"].equals(fixture["payload"][6]["selection"]["sha256"]));
    control.onHide();
    Test.assert(control.downloaded==null&&control.renderer==null);
    var faults=0;
    for(var disposition=0;disposition<3;disposition+=1){
        for(var at=1;at<=reads;at+=1){
            var store=new ResourceAssetStore();var view=resourceBuildView(fixture,store);
            store.objectReads=0;store.failAt=at;store.failure=disposition;
            resourceFinishBuild(view);
            Test.assertMessage(view.downloaded==null&&view.sfrBuild==null&&view.sfrTimer==null,"failed production read never publishes partial resources");
            Test.assert(store.read("sf.raster.active")==null);
            resourceAssertFacts(view);view.onUpdate(new MenuDraw());
            Test.assert(view.renderer!=null);
            store.failAt=0;
            // A real hide/show clears the failed view lease. A causal completed
            // batch is already durable and can be re-admitted on reopening.
            view.onHide();view.onShow();view.onUpdate(new MenuDraw());view.prepareVisual();resourceFinishBuild(view);
            Test.assertMessage(view.downloaded instanceof NativeSfrRenderer,"ordinary reopen retries a complete durable batch");
            view.onHide();faults+=1;
        }
    }
    logger.debug("REAL_ASSET_BUILD native_bitmap_roles=3 objects=9 control_steps="+steps+" read_boundaries="+reads+" faults="+faults+" recovery=true");
    return true;
}

(:typecheck(false)) module ResourceAllocation {
    var count=0;var failAt=0;var returnNull=false;
}
(:test,:typecheck(false)) class ResourceDecoder extends NativeSfrDecoder {
    function initialize(store,descriptor){NativeSfrDecoder.initialize(store,descriptor);}
    function createBitmap(options){
        ResourceAllocation.count+=1;
        if(ResourceAllocation.count==ResourceAllocation.failAt){
            if(ResourceAllocation.returnNull){return null;}
            throw new Lang.InvalidValueException("bitmap allocation denied");
        }
        return NativeSfrDecoder.createBitmap(options);
    }
}
(:test,:typecheck(false)) class ResourceBuild extends NativeSfrBuild {
    function initialize(store,base,packet){NativeSfrBuild.initialize(store,base,packet);}
    function createDecoder(descriptor){return new ResourceDecoder(store,descriptor);}
}
(:test,:typecheck(false)) class ResourceAllocationView extends ResourceView {
    var lastBuild=null;
    function initialize(){ResourceView.initialize();}
    function createSfrBuild(store,base,packet){lastBuild=new ResourceBuild(store,base,packet);return lastBuild;}
}
(:test,:typecheck(false)) function realBitmapAllocationFailuresRecover(logger) {
    var fixture=WatchUi.loadResource(Rez.JsonData.NativeResourceFixture);
    var faults=0;
    for(var mode=0;mode<2;mode+=1){
        // A matched map uses two allocations, followed by rocket and country.
        for(var at=1;at<=4;at+=1){
            var store=new ResourceAssetStore();var packet=resourceInstall(fixture,store);
            var view=new ResourceAllocationView();view.setPacket(packet);view.onShow();view.onUpdate(new MenuDraw());
            view.setAssetCache(new NativeRenderSource(store,"https://resources.test",packet.bridge));
            ResourceAllocation.count=0;ResourceAllocation.failAt=at;ResourceAllocation.returnNull=mode==1;
            view.prepareVisual();resourceFinishBuild(view);
            Test.assert(ResourceAllocation.count==at&&view.downloaded==null&&view.sfrBuild==null&&view.sfrTimer==null);
            Test.assert(view.lastBuild.result==null&&view.lastBuild.decoder==null&&view.lastBuild.pendingRead==null&&view.lastBuild.store==null);
            resourceAssertFacts(view);
            ResourceAllocation.failAt=0;view.onHide();view.onShow();view.onUpdate(new MenuDraw());view.prepareVisual();resourceFinishBuild(view);
            Test.assert(view.downloaded instanceof NativeSfrRenderer);view.onHide();faults+=1;
        }
    }
    // The unmatched map outline adds the third map allocation. Use the same
    // native decoder and real 390px buffers, with only allocation denied.
    for(var mode=0;mode<2;mode+=1){
        var store=new ResourceAssetStore();resourceInstall(fixture,store);
        var shard=fixture["refs"][2];
        var descriptor={"canvas"=>[390,390],"channels"=>3,"pixelSha256"=>fixture["pixels"]["map"],"shards"=>[[1,sfrCompactDigest(shard[1]),shard[2]]]};
        ResourceAllocation.count=0;ResourceAllocation.failAt=3;ResourceAllocation.returnNull=mode==1;var caught=false;
        try{new ResourceDecoder(store,descriptor);}catch(e){caught=true;}
        Test.assert(caught&&ResourceAllocation.count==3);faults+=1;
    }
    ResourceAllocation.failAt=0;
    logger.debug("REAL_BITMAP_ALLOCATION phases=5 null_and_throw="+faults+" view_facts_retry=true native_buffers=true");
    return true;
}

(:test,:typecheck(false)) class ResourceApp extends SpaceFoxApp {
    var store;
    var failReload=false;
    function initialize(adapter){SpaceFoxApp.initialize();store=adapter;}
    function createView() as SpaceFoxView {
        var current=new ResourceView();var fields=new ResourceFieldPort();
        fields.fakeApi.values=[11,22,"third","fourth"];
        current.selectedFields=fields;current.fitness.selectedFields=fields;return current;
    }
    function createCache(url) as NativeCache {return new NativeCache(url,store);}
    function feedUrl() as String {return "https://resources.test";}
    function createForegroundTransfer(url,adapter) as NativeTransfer {return new NativeTransfer(url,store);}
    function currentUtc() as Lang.Long {return 1794818604l;}
    function currentDisplayMode() as System.DisplayMode {return (view as ResourceView).mode;}
    function initialSettings() as SceneSettings {return new SceneSettings({"Language"=>0,"Field1"=>6,"Field2"=>6,"Field3"=>6,"Field4"=>6});}
    function armForeground(transfer,now) as Void {}
    function syncForegroundReminders(adapter,now) as Void {}
    function requestForegroundFrame() as Void {}
    function traceMessage(message) as Void {}
    function performReload() as Void {
        if(failReload){throw new Lang.InvalidValueException("foreground loader unavailable");}
        SpaceFoxApp.performReload();
    }
}
(:test,:typecheck(false)) function resourceAppFrame(view) {
    view.onUpdate(new MenuDraw());
    if(view.timers.size()>0){view.timers[view.timers.size()-1].fire();}
    view.onUpdate(new MenuDraw());
}
(:test,:typecheck(false)) function realAppResourceEntryAndRecovery(logger) {
    var store=new ResourceAssetStore();var raw=WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"];
    Test.assert(new NativeTrustedStore(store,"https://resources.test").save(raw));
    var app=new ResourceApp(store);var view=app.getInitialView()[0] as ResourceView;
    Test.assert(view.pendingLoader==app&&!view.visible());
    view.onShow();resourceAppFrame(view);resourceAssertFacts(view);
    Test.assert(view.renderer!=null&&view.selectedFields.active());
    Test.assert(app.getSettingsView()!=null&&!view.visible()&&view.renderer==null&&view.presentation.label==null);
    view.onShow();resourceAppFrame(view);resourceAssertFacts(view);
    view.mode=System.DISPLAY_MODE_LOW_POWER;app.onDisplayModeChanged();view.onUpdate(new MenuDraw());
    Test.assert(!view.selectedFields.active());
    view.mode=System.DISPLAY_MODE_OFF;app.onDisplayModeChanged();
    Test.assert(view.displayMode()==-1&&view.presentation.aodContextFont==null);
    app.onSettingsChanged();Test.assert(view.renderer==null||!view.selectedFields.active());
    view.mode=System.DISPLAY_MODE_HIGH_POWER;app.onDisplayModeChanged();
    app.failReload=true;resourceAppFrame(view);
    Test.assert(!view.canForegroundWork());resourceAssertFacts(view);
    app.failReload=false;resourceAppFrame(view);
    Test.assert(view.renderer!=null&&view.canForegroundWork());
    var newer=WatchUi.loadResource(Rez.JsonData.CountdownCaptured)["payload"];
    newer[1]["generation"]+=1;newer[3][20]=1795042260l;
    app.onBackgroundData({"base"=>"https://resources.test","volatileSnapshot"=>newer});
    resourceAppFrame(view);
    Test.assert(view.context.displayTarget==1795042260l&&view.renderer!=null);
    app.onSettingsChanged();resourceAppFrame(view);
    Test.assert(view.context.displayTarget==1795042260l&&view.renderer!=null);
    app.onStop(null);
    Test.assert(app.view==null&&app.feed==null&&view.pendingLoader==null&&view.renderer==null);
    Test.assert(!view.selectedFields.active()&&view.selectedFields.changeCallback==null&&view.presentation.label==null);
    logger.debug("REAL_APP_ENTRY getInitialView menu settings LOW_OFF_wake loader_retry background stop=true native_resources=true");
    return true;
}
