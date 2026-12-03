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

// Independent timer ownership model. Expected acquisitions are derived from
// events, never discovered by enumerating the implementation's timers.
(:test,:typecheck(false)) class EffectFaults {
 var startFails=false;var stopFails=false;var loadFails=false;var modeFails=false;var loadCalls=0;
 function reloadFeed(){loadCalls+=1;if(loadFails){throw new Lang.InvalidValueException("injected loader failure");}}
}
(:test,:typecheck(false)) class EffectFaultTimer extends PbtTimer {
 var faults;
 function initialize(input){PbtTimer.initialize();faults=input;}
 function start(cb as Method,ms as Number,repeat as Boolean) as Void {
  PbtTimer.start(cb,ms,repeat);if(faults.startFails){throw new Lang.InvalidValueException("injected timer start failure");}
 }
 function stop() as Void {stops+=1;if(faults.stopFails){throw new Lang.InvalidValueException("injected timer stop failure");}}
}
(:test,:typecheck(false)) class EffectFaultView extends PbtView {
 var faults;
 function initialize(){PbtView.initialize();faults=new EffectFaults();pendingLoader=faults;}
 function deviceMode() as System.DisplayMode {if(faults.modeFails){throw new Lang.InvalidValueException("injected mode read failure");}return fakeMode;}
 function newViewTimer() as Toybox.Timer.Timer {var timer=new EffectFaultTimer(faults);timers.add(timer);return timer;}
}
(:test,:typecheck(false)) class LifecycleEffectTrace {
 var view;var state=0;var mode=System.DISPLAY_MODE_HIGH_POWER;
 var pending=false;var current=-1;var expected=[];var callbacks=[];
 var sampled=null;var fitness=0;var trace=[];var startFails=false;var stopFails=false;var loadFails=false;var modeFails=false;var loads=0;
 var coverage={"show_applied"=>0,"show_duplicate"=>0,"hide_applied"=>0,"hide_duplicate"=>0,"mode_applied"=>0,"mode_duplicate"=>0,"mode_hidden"=>0,"queue_applied"=>0,"queue_rejected"=>0,"delivery_applied"=>0,"delivery_consumed"=>0,"delivery_cancelled"=>0,"delivery_empty"=>0,"clock"=>0,"start_failure"=>0,"stop_failure"=>0,"loader_failure"=>0,"loader_success"=>0,"mode_failure"=>0,"mode_success"=>0};
 function initialize(target){view=target;}
 function cancel(){if(current>=0){expected[current][0]+=1;expected[current][1]=false;current=-1;if(stopFails){coverage["stop_failure"]+=1;}}}
 function observe(){
  if(state==0){coverage["mode_hidden"]+=1;return;}
  var next=mode==System.DISPLAY_MODE_HIGH_POWER?2:(mode==System.DISPLAY_MODE_OFF?3:1);
  if(next==state){coverage["mode_duplicate"]+=1;return;}
  coverage["mode_applied"]+=1;state=next;sampled=null;
  if(next==2){pending=true;}else{pending=false;cancel();}
 }
 function queue(){
  if(state==2&&pending&&current<0){coverage["queue_applied"]+=1;pending=false;current=expected.size();expected.add([0,true,false]);if(startFails){coverage["start_failure"]+=1;cancel();pending=true;}}
  else{coverage["queue_rejected"]+=1;}
  view.queueResumeAfterFrame();
  while(callbacks.size()<expected.size()){
   var index=callbacks.size();callbacks.add(index<view.timers.size()?view.timers[index].callback:null);
  }
 }
 function step(event,arg){
  trace.add([event,arg]);
  if(event==0){if(state==0){coverage["show_applied"]+=1;state=3;if(modeFails){coverage["mode_failure"]+=1;}else{coverage["mode_success"]+=1;observe();}}else{coverage["show_duplicate"]+=1;}view.onShow();queue();}
  else if(event==1){if(state!=0){coverage["hide_applied"]+=1;state=0;pending=false;sampled=null;cancel();}else{coverage["hide_duplicate"]+=1;}view.onHide();}
  else if(event>=2&&event<=4){mode=event==2?System.DISPLAY_MODE_HIGH_POWER:(event==3?System.DISPLAY_MODE_LOW_POWER:System.DISPLAY_MODE_OFF);observe();view.fakeMode=mode;view.syncDisplayMode(mode);}
  else if(event==5){queue();}
  else if(event==7){coverage["clock"]+=1;view.clock.now+=arg;}
  else if(event==8){startFails=arg%2==1;view.faults.startFails=startFails;}
  else if(event==9){stopFails=arg%2==1;view.faults.stopFails=stopFails;}
  else if(event==10){loadFails=arg%2==1;view.faults.loadFails=loadFails;}
  else if(event==11){modeFails=arg%2==1;view.faults.modeFails=modeFails;}
  else if(callbacks.size()==0){coverage["delivery_empty"]+=1;}
  else{
   var index=arg%callbacks.size();var entry=expected[index];var active=state==2&&current==index&&entry[1];
   var oldUpdates=view.updates;var oldFitness=view.fitnessCalls;var oldReady=view.canForegroundWork();
   if(active){coverage["delivery_applied"]+=1;current=-1;entry[1]=false;entry[2]=true;
    if(modeFails){pending=true;coverage["mode_failure"]+=1;}
    else{coverage["mode_success"]+=1;
     var now=view.clock.now;if(sampled==null||now<sampled||now-sampled>=60){fitness+=1;sampled=now;}
     loads+=1;if(loadFails){pending=true;coverage["loader_failure"]+=1;}else{coverage["loader_success"]+=1;}
    }
   }else if(entry[2]){coverage["delivery_consumed"]+=1;}else{coverage["delivery_cancelled"]+=1;}
   if(callbacks[index]!=null){callbacks[index].invoke();}
   if(!active&&(oldUpdates!=view.updates||oldFitness!=view.fitnessCalls||oldReady!=view.canForegroundWork())){return false;}
  }
  return matches();
 }
 function matches(){
  if(view.visible()!=(state!=0)||view.canForegroundWork()!=(state==2&&!pending&&current<0)||view.timers.size()!=expected.size()||view.fitnessCalls!=fitness||view.faults.loadCalls!=loads){return false;}
  for(var i=0;i<expected.size();i+=1){var timer=view.timers[i];if(timer.starts!=1||timer.period!=50||timer.repeating||timer.stops!=expected[i][0]||callbacks[i]==null){return false;}}
  return true;
 }
 function finish(){step(1,0);var updates=view.updates;var calls=view.fitnessCalls;for(var i=0;i<callbacks.size();i+=1){callbacks[i].invoke();}return matches()&&view.updates==updates&&view.fitnessCalls==calls;}
}
(:test,:typecheck(false)) class MissingResumeSchedule extends EffectFaultView {
 function initialize(){EffectFaultView.initialize();}
 function queueResumeAfterFrame() as Void {}
}
(:test,:typecheck(false)) function lifecycleEffectOracleRejectsMissingSchedule(logger){
 var mutant=new LifecycleEffectTrace(new MissingResumeSchedule());
 Test.assertMessage(!mutant.step(0,0),"independent oracle must reject a missing first timer acquisition");return true;
}
(:typecheck(false)) function runGeneratedLifecycleEffects(firstSeed,seedCount){
 var total=0;
 for(var seed=firstSeed;seed<firstSeed+seedCount;seed+=1){
  var random=new OwnerRandom(seed);var run=new LifecycleEffectTrace(new EffectFaultView());
  var prefix=[[6,0],[8,1],[0,0],[6,0],[5,0],[8,0],[10,1],[5,0],[6,2],[10,0],[5,0],[6,3],[9,1],[0,0],[0,0],[6,2],[7,61],[3,0],[2,0],[2,0],[5,0],[1,0],[1,0],[6,4],[4,0],[0,0],[3,0],[2,0],[5,0],[6,5],[4,0],[3,0],[1,0],[2,0],[11,1],[0,0],[11,0],[2,0],[5,0],[11,1],[6,-1],[11,0],[5,0],[6,-1],[1,0]];
  var count=prefix.size()+12+random.draw(33);
  for(var i=0;i<count;i+=1){var event=i<prefix.size()?prefix[i][0]:random.draw(12);var arg=i<prefix.size()?prefix[i][1]:(event==7?random.draw(181)-60:random.draw(100));
   if(event==6&&arg== -1){arg=run.expected.size()-1;}
   ownerCheck(run.step(event,arg),"effect-transition",seed,i,run.trace,[run.state,run.pending,run.current,run.expected.size(),run.fitness],[run.view.visible(),run.view.canForegroundWork(),run.view.timers.size(),run.view.fitnessCalls]);total+=1;
  }
  ownerCheck(run.finish(),"effect-trace-end",seed,count,run.trace,true,false);
  var keys=run.coverage.keys();for(var i=0;i<keys.size();i+=1){ownerCheck(run.coverage[keys[i]]>0,"effect-required-coverage",seed,count,run.trace,keys[i],run.coverage[keys[i]]);}recordCoverage(run.coverage);
 }
 return total;
}
(:test,:typecheck(false)) function generatedLifecycleEffects(logger){
 var total=runGeneratedLifecycleEffects(1,64);logger.debug("GENERATED_LIFECYCLE_EFFECTS seeds=64 events="+total+" after_each=true end=true external_timer=fake independent_effects=true");return true;
}
