import Toybox.Lang;
import Toybox.Test;
import Toybox.System;

// Model synchronous teardown at the OS registration/subscription boundary.
(:test,:typecheck(false)) class AcquisitionApi extends PbtComplicationApi {
 var owner;var where=0;var fired=false;var callback=null;
 function register(cb){callback=cb;PbtComplicationApi.register(cb);if(cb!=null&&where==1&&!fired){fired=true;owner.stop();}}
 function subscribe(id){subscriptions+=1;if(where==2&&!fired){fired=true;owner.stop();}return true;}
}
(:test,:typecheck(false)) class AcquisitionFields extends PbtSelectedFields {
 function initialize(){PbtSelectedFields.initialize();fakeApi=new AcquisitionApi();fakeApi.owner=self;api=fakeApi;}
}
(:test,:typecheck(false)) function stopDuringAcquisition(logger){
 for(var mode=1;mode<=2;mode+=1){var f=new AcquisitionFields();f.fakeApi.where=mode;f.start(["custom1","custom2","custom3","custom4"],f.method(:callback));
  Test.assert(!f.active());Test.assert(f.fakeApi.callback==null);Test.assertEqual(f.fakeApi.unregistrations,1);
  Test.assertEqual(f.fakeApi.unsubscriptions,mode==2?1:0);Test.assertEqual(f.subscribed.size(),0);
 }
 return true;
}

(:test,:typecheck(false)) class ThrowingStopTimer extends PbtTimer {
 function initialize(){PbtTimer.initialize();}
 function stop() as Void {stops+=1;throw new Lang.InvalidValueException("timer stop failed");}
}
(:test,:typecheck(false)) class StopFailureView extends PbtView {
 function initialize(){PbtView.initialize();}
 function newViewTimer() as Toybox.Timer.Timer {var t=new ThrowingStopTimer();timers.add(t);return t;}
}
(:test,:typecheck(false)) function timerStopFailureKeepsCleanup(logger){
 var view=new StopFailureView();var fields=new PbtSelectedFields();view.selectedFields=fields;view.fitness.selectedFields=fields;view.onShow();
 fields.start(["custom1","custom2","custom3","custom4"],view.method(:fieldsChanged));view.queueResumeAfterFrame();
 var threw=false;try{view.onHide();}catch(e){threw=true;}
 Test.assert(!threw);Test.assert(!view.visible());Test.assert(!fields.active());Test.assertEqual(fields.fakeApi.unsubscriptions,4);
 var optional=new ThrowingStopTimer();view.sfrTimer=optional;threw=false;try{view.stopSfrTimer();}catch(e){threw=true;}
 Test.assert(!threw);Test.assert(view.sfrTimer==null);return true;
}

// Captured OS deliveries remain callable even after stop reports success/failure.
(:test,:typecheck(false)) function staleTimerCannotAffectSuccessor(logger){
 for(var failure=0;failure<2;failure+=1){
  var view=failure==0?new PbtView():new StopFailureView();view.onShow();view.queueResumeAfterFrame();
  var first=view.timers[0].callback;view.onHide();view.onShow();view.queueResumeAfterFrame();
  var second=view.timers[1];Test.assert(second.callback!=null&&!view.canForegroundWork());first.invoke();
  Test.assert(second.callback!=null&&!view.canForegroundWork());
  view.onHide();
  view.onShow();view.layoutReady=true;view.startSfrTimer();var old=view.sfrTimer;var stale=old.callback;
  view.onHide();view.onShow();view.layoutReady=true;view.startSfrTimer();var current=view.sfrTimer;Test.assert(current!=null);stale.invoke();
  Test.assert(view.sfrTimer==current&&current.callback!=null);view.onHide();
 }
 return true;
}

(:test,:typecheck(false)) class StartFailureTimer extends ThrowingStopTimer {
 var failStart=true;
 function initialize(){ThrowingStopTimer.initialize();}
 function start(cb as Method,ms as Number,repeat as Boolean) as Void {
  PbtTimer.start(cb,ms,repeat);
  if(failStart){throw new Lang.InvalidValueException("timer start failed");}
 }
}
(:test,:typecheck(false)) class StartFailureView extends PbtView {
 var failStart=true;
 function initialize(){PbtView.initialize();}
 function newViewTimer() as Toybox.Timer.Timer {var t=new StartFailureTimer();t.failStart=failStart;timers.add(t);return t;}
}
(:test,:typecheck(false)) function timerStartFailureRecovers(logger){
 var view=new StartFailureView();view.onShow();view.queueResumeAfterFrame();var stale=view.timers[0].callback;
 Test.assert(stale!=null&&!view.canForegroundWork());stale.invoke();Test.assert(!view.canForegroundWork());
 view.failStart=false;view.queueResumeAfterFrame();Test.assertEqual(view.timers.size(),2);
 view.timers[1].fire();Test.assert(view.canForegroundWork());view.onHide();
 view.onShow();view.layoutReady=true;view.failStart=true;view.startSfrTimer();
 Test.assert(view.sfrTimer==null);stale=view.timers[2].callback;
 view.failStart=false;view.startSfrTimer();var current=view.sfrTimer;stale.invoke();
 Test.assert(current!=null&&view.sfrTimer==current);view.onHide();return true;
}

// Every delivery is a controllable event, including queued callbacks retained
// after failed SDK stop. Invariants run after each event and at trace end.
(:test,:typecheck(false)) function generatedLifecycleEffects(logger){
 var total=0;
 for(var seed=1;seed<=64;seed+=1){
  var random=new OwnerRandom(seed);var view=seed%2==0?new PbtView():new StopFailureView();
  var shown=false;var mode=System.DISPLAY_MODE_HIGH_POWER;var deliveries=[];var trace=[];
  var prefix=[0,1,0,6,3,6,2,5,6,4,0,2,5,1,6];var count=prefix.size()+12+random.draw(33);
  for(var i=0;i<count;i+=1){
   var event=i<prefix.size()?prefix[i]:random.draw(7);var which=deliveries.size()==0?0:random.draw(deliveries.size());
   trace.add([event,which]);var before=view.timers.size();
   if(event==0){shown=true;view.onShow();view.queueResumeAfterFrame();}
   else if(event==1){shown=false;view.onHide();}
   else if(event>=2&&event<=4){
    mode=event==2?System.DISPLAY_MODE_HIGH_POWER:(event==3?System.DISPLAY_MODE_LOW_POWER:System.DISPLAY_MODE_OFF);
    view.fakeMode=mode;view.syncDisplayMode(mode);
   }else if(event==5){view.queueResumeAfterFrame();}
   else if(deliveries.size()>0){
    var entry=deliveries[which];var oldCalls=view.fitnessCalls;var oldUpdates=view.updates;var oldReady=view.canForegroundWork();
    entry[0].invoke();
    if(!entry[1]){ownerCheck(view.fitnessCalls==oldCalls&&view.updates==oldUpdates&&view.canForegroundWork()==oldReady,"cancelled-timer-no-effects",seed,i,trace,[oldCalls,oldUpdates,oldReady],[view.fitnessCalls,view.updates,view.canForegroundWork()]);}
    entry[1]=false;
   }
   var active=shown&&mode==System.DISPLAY_MODE_HIGH_POWER;
   if(!active){for(var j=0;j<deliveries.size();j+=1){deliveries[j][1]=false;}}
   for(var j=before;j<view.timers.size();j+=1){if(view.timers[j].callback!=null){deliveries.add([view.timers[j].callback,active]);}}
   ownerCheck(view.visible()==shown&&(active||!view.canForegroundWork()),"effect-lifecycle-owner",seed,i,trace,[shown,active],[view.visible(),view.canForegroundWork()]);total+=1;
  }
  view.onHide();var calls=view.fitnessCalls;var updates=view.updates;
  for(var i=0;i<deliveries.size();i+=1){deliveries[i][0].invoke();}
  ownerCheck(!view.visible()&&view.fitnessCalls==calls&&view.updates==updates,"effect-trace-end",seed,count,trace,[calls,updates],[view.fitnessCalls,view.updates]);
 }
 logger.debug("GENERATED_LIFECYCLE_EFFECTS seeds=64 events="+total+" after_each=true end=true external_timer=fake");return true;
}
