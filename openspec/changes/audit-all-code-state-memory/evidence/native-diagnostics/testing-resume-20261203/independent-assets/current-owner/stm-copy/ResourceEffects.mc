import Toybox.Lang;
import Toybox.Test;

(:test,:typecheck(false)) class ClipFailureDc {
 var clipped=false;var clears=0;var draws=0;var failDraw=true;
 function setClip(x,y,w,h){clipped=true;}
 function drawBitmap(x,y,bitmap){draws+=1;if(failDraw){throw new Lang.InvalidValueException("injected bitmap draw failure");}}
 function clearClip(){clipped=false;clears+=1;}
}
(:test,:typecheck(false)) function rocketDrawFailureRestoresClip(logger){
 var renderer=new NativeVisualRenderer();renderer.bitmap={};var dc=new ClipFailureDc();var caught=false;
 try{renderer.draw(dc,0.0,0);}catch(e){caught=true;}
 Test.assert(caught);Test.assertMessage(!dc.clipped&&dc.clears==1,"bitmap failure must release caller clip");
 dc.failDraw=false;renderer.draw(dc,0.0,0);Test.assert(!dc.clipped&&dc.clears==2&&dc.draws==2);return true;
}

(:test,:typecheck(false)) class FailingCallbackService extends FeedService {
 var afterConsume=false;var cancels=0;var rearms=0;var exits=0;
 function initialize(){FeedService.initialize();}
 function receiveSnapshot(code,data) as Void {if(afterConsume){callbackAllowed();}throw new Lang.InvalidValueException("injected response failure");}
 function log(message as String) as Void {}
 function cancelOutstanding() as Void {cancels+=1;}
 function rearm() as Void {rearms+=1;}
 function leave() as Void {exits+=1;}
}
(:test,:typecheck(false)) function callbackFailureTerminatesAndRecovers(logger){
 for(var phase=0;phase<2;phase+=1){
  var service=new FailingCallbackService();service.afterConsume=phase==1;
  var id=service.flight.begin();var callback=new NativeRequestCallback(service,id,0);var escaped=false;
  try{callback.deliver(200,null);}catch(e){escaped=true;}
  Test.assertMessage(!escaped,"callback failure must terminate through service owner");
  Test.assert(service.flight.finished()&&service.rearms==1&&service.exits==1&&service.cancels==(phase==0?1:0));
  callback.deliver(200,null);Test.assert(service.exits==1&&service.rearms==1);
  Test.assertEqual(service.flight.startSession(false),1);Test.assert(service.flight.canStart());
 }
 return true;
}

(:test,:typecheck(false)) class ReentrantResponseService extends FailingCallbackService {
 var sent=[];var accepted=0;var failCancel=false;
 function initialize(){FailingCallbackService.initialize();}
 function nowMillis() as Number {return 0;}
 function sendRequest(path,callback) as Void {
  sent.add(callback);
  if(path.equals("first")){callback.invoke(200,"first");throw new Lang.InvalidValueException("old send failed after completion");}
 }
 function receiveBatch(code,data) as Void {if(!callbackAllowed()){return;}accepted+=1;if(data.equals("first")){request("second",1);}}
 function cancelOutstanding() as Void {cancels+=1;if(failCancel){throw new Lang.InvalidValueException("cancel failed");}}
}
(:test,:typecheck(false)) function callbackLeaseOwnershipAndReentrantCompletion(logger){
 var service=new ReentrantResponseService();service.startDeadline();service.request("first",1);
 Test.assert(service.sent.size()==2&&service.accepted==1&&service.flight.state==1&&service.exits==0);
 var successor=service.pendingCallback;Test.assert(successor!=null&&successor.owner==service);
 service.sent[0].invoke(200,"late");Test.assert(service.pendingCallback==successor&&service.accepted==1);
 service.sent[1].invoke(200,"second");Test.assert(service.accepted==2&&service.pendingCallback==null&&successor.owner==null&&service.flight.canStart());
 service.request("third",1);var cancelled=service.pendingCallback;service.failCancel=true;service.finish();
 Test.assert(service.pendingCallback==null&&cancelled.owner==null&&service.exits==1&&service.cancels==1);
 service.sent[2].invoke(200,"cancelled");Test.assert(service.accepted==2&&service.exits==1);return true;
}

(:test,:typecheck(false)) class FailingHideView extends PbtView {
 function initialize(){PbtView.initialize();}
 function onHide() as Void {PbtView.onHide();throw new Lang.InvalidValueException("injected hide failure");}
}
(:test,:typecheck(false)) function appStopDetachesAfterTeardownFailure(logger){
 var app=new PbtForegroundApp(new PbtMemoryStore());var view=new FailingHideView();
 app.view=view;app.feed=new NativeCache("https://pbt.invalid",app.testStore);view.pendingLoader=app;
 view.onShow();view.queueResumeAfterFrame();var late=view.timers[0].callback;var escaped=false;
 try{app.onStop(null);}catch(e){escaped=true;}
 Test.assertMessage(!escaped&&app.view==null&&app.feed==null&&view.pendingLoader==null,"stop must detach application ownership even when view cleanup throws");
 var updates=view.updates;late.invoke();Test.assert(!view.visible()&&view.updates==updates);return true;
}

(:test,:typecheck(false)) class ThrowingReminderServices extends PbtReminderServices {
 var failPost=true;var calls=0;
 function post(slot,scene){calls+=1;if(failPost){throw new Lang.InvalidValueException("injected notification failure");}PbtReminderServices.post(slot,scene);}
}
(:test,:typecheck(false)) function reminderPostFailureIsContained(logger){
 var run=new ReminderTrace();run.publish();var ports=new ThrowingReminderServices();ports.time=run.now;
 LaunchReminder.wakeWithServices(run.cache,run.now,null,ports,ports);
 Test.assert(ports.calls==1&&ports.posts.size()==0);
 LaunchReminder.wakeWithServices(run.cache,run.now,null,ports,ports);Test.assert(ports.calls==1);
 ports.failPost=false;ports.time+=300;
 LaunchReminder.wakeWithServices(run.cache,ports.time,null,ports,ports);
 Test.assert(ports.calls==2&&ports.posts.size()==1);return true;
}

(:test,:typecheck(false)) class FailingResumeView extends PbtView {
 var failResume=true;
 function initialize(){PbtView.initialize();}
 function resumeAfterFrame() as Void {
  if(failResume){throw new Lang.InvalidValueException("injected deferred work failure");}
  PbtView.resumeAfterFrame();
 }
}
(:test,:typecheck(false)) function timerCallbackFailureReleasesAndRecovers(logger){
 var view=new FailingResumeView();view.onShow();view.queueResumeAfterFrame();var escaped=false;
 try{view.timers[0].fire();}catch(e){escaped=true;}
 Test.assertMessage(!escaped&&!view.canForegroundWork(),"failed deferred work must return through the timer owner");
 view.failResume=false;view.queueResumeAfterFrame();Test.assert(view.timers.size()==2);
 view.timers[1].fire();Test.assert(view.canForegroundWork());view.onHide();return true;
}

(:test,:typecheck(false)) class ReentrantResumeFailureView extends PbtView {
 var reenter=true;
 function initialize(){PbtView.initialize();}
 function resumeAfterFrame() as Void {
  PbtView.resumeAfterFrame();
  if(reenter){reenter=false;onHide();onShow();queueResumeAfterFrame();throw new Lang.InvalidValueException("old timer failed after successor acquisition");}
 }
}
(:test,:typecheck(false)) function timerFailureCannotCancelSuccessor(logger){
 var view=new ReentrantResumeFailureView();view.onShow();view.queueResumeAfterFrame();var stale=view.timers[0].callback;
 view.timers[0].fire();Test.assert(view.timers.size()==2&&!view.canForegroundWork());
 var successor=view.timers[1];Test.assert(successor.callback!=null&&successor.stops==0);
 stale.invoke();Test.assert(successor.callback!=null&&successor.stops==0);
 successor.fire();Test.assert(view.canForegroundWork());view.onHide();return true;
}
(:test,:typecheck(false)) class FailingVisualTimerView extends PbtArtView {
 function initialize(){PbtArtView.initialize();}
 function sfrStep() as Void {throw new Lang.InvalidValueException("injected queued decoder timer failure");}
}
(:test,:typecheck(false)) function visualTimerFailureRetainsFactsAndWaitsForNewBatch(logger){
 var view=new FailingVisualTimerView();view.onShow();view.layoutReady=true;
 var value=pbtSnapshot(1,1795042260l);
 value[6]={"selection"=>{"sha256"=>"selection"},"transfer"=>{"sha256"=>"transfer"},"ids"=>[],"site"=>null};
 view.setPacket(new NativeTrustedPacket(value));
 view.setAssetCache(new PbtArtSource(new PbtMemoryStore()));view.prepareVisual();
 Test.assert(view.sceneLifecycle.pending()&&view.sfrTimer!=null);var timer=view.sfrTimer;timer.fire();
 Test.assert(!view.sceneLifecycle.pending()&&view.sfrTimer==null&&view.context.displayTarget==1795042260l);
 view.prepareVisual();Test.assert(!view.sceneLifecycle.pending());
 var newer=new PbtArtSource(new PbtMemoryStore());newer.serial=2;view.setAssetCache(newer);view.prepareVisual();
 Test.assert(view.sceneLifecycle.pending());view.onHide();return true;
}

(:test,:typecheck(false)) class FailingReloadApp extends PbtForegroundApp {
 var reloadFails=true;var reloadCalls=0;
 function initialize(store){PbtForegroundApp.initialize(store);}
 function reloadFeed() as Void {
  reloadCalls+=1;if(reloadFails){throw new Lang.InvalidValueException("injected foreground loader failure");}
  SpaceFoxApp.reloadFeed();
 }
}
(:test,:typecheck(false)) function loaderFailureRetainsSceneAndAllowsRetry(logger){
 var store=new PbtMemoryStore();Test.assert(new NativeTrustedStore(store,"https://pbt.invalid").save(pbtSnapshot(1,1795042260l)));
 var app=new FailingReloadApp(store);app.osMode=Toybox.System.DISPLAY_MODE_HIGH_POWER;app.getInitialView();app.performReload();
 var view=app.view as PbtView;view.onShow();view.onUpdate(new PbtGraphics());view.timers[0].fire();
 Test.assert(app.reloadCalls==1&&view.context.displayTarget==1795042260l);
 app.reloadFails=false;view.resumeAfterAdmission();view.onUpdate(new PbtGraphics());view.timers[view.timers.size()-1].fire();
 Test.assert(app.reloadCalls==2&&view.context.displayTarget==1795042260l);app.onStop(null);return true;
}
(:test,:typecheck(false)) function lowLoaderFailureRetriesOnNextFrame(logger){
 var store=new PbtMemoryStore();Test.assert(new NativeTrustedStore(store,"https://pbt.invalid").save(pbtSnapshot(1,1795042260l)));
 var app=new FailingReloadApp(store);app.getInitialView();app.performReload();var view=app.view as PbtView;
 view.onShow();view.onUpdate(new PbtGraphics());Test.assert(app.reloadCalls==1&&view.lowNeedsLoader&&view.timers.size()==0);
 app.reloadFails=false;view.clock.now+=60;view.onUpdate(new PbtGraphics());
 Test.assert(app.reloadCalls==2&&!view.lowNeedsLoader&&view.context.displayTarget==1795042260l&&view.timers.size()==0);
 app.onStop(null);return true;
}
(:test,:typecheck(false)) class HiddenStartupApp extends PbtForegroundApp {
 var modeReads=0;
 function initialize(){PbtForegroundApp.initialize(new PbtMemoryStore());}
 function currentDisplayMode() as Toybox.System.DisplayMode {modeReads+=1;return osMode;}
}
(:test,:typecheck(false)) function initialHiddenViewDefersDisplayRead(logger){
 var app=new HiddenStartupApp();app.getInitialView();Test.assert(app.modeReads==0&&!app.view.visible());
 app.view.onShow();Test.assert(app.view.visible()&&app.view.displayMode()==app.view.LOW);app.onStop(null);return true;
}

(:test,:typecheck(false)) class DisposePacket {var bridge={"selection"=>{"sha256"=>"selection"}};}
(:test,:typecheck(false)) function nativeReadAndBuildDisposeDropAllReferences(logger){
 var store=new PbtMemoryStore();var ref=assetRef("{}",0);store.write("sf.obj."+ref["sha256"],"{}");
 var build=new NativeSfrBuild(store,"https://dispose.test",new DisposePacket());
 var read=new NativeSfrReadJob(build,ref,false);var steps=0;while(!read.step()){steps+=1;Test.assert(steps<100);}
 Test.assert(read.result instanceof Dictionary);read.dispose();read.dispose();
 Test.assert(read.owner==null&&read.ref==null&&read.raw==null&&read.hashJob==null&&read.parser==null&&read.result==null);
 build.pendingRead=new NativeSfrReadJob(build,ref,false);build.dispose();build.dispose();
 Test.assert(build.store==null&&build.selection==null&&build.names==null&&build.pendingRead==null&&build.packet==null&&build.result==null&&build.immutable==null&&build.scene==null&&build.pendingDescriptor==null&&build.expected.size()==0);return true;
}
