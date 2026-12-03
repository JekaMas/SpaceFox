import Toybox.Lang;import Toybox.Test;import Toybox.System;
(:test,:typecheck(false)) class DefaultReloadFaultApp extends PbtForegroundApp {
 var failReload=false;var reloadCalls=0;
 function initialize(store){PbtForegroundApp.initialize(store);}
 function performReload() as Void {reloadCalls+=1;if(failReload){throw new Lang.InvalidValueException("default reload failure");}SpaceFoxApp.performReload();}
}
(:test,:typecheck(false)) function defaultLoaderFailureKeepsTheOwnedRetry(logger){
 var store=new PbtMemoryStore();Test.assert(new NativeTrustedStore(store,"https://pbt.invalid").save(pbtSnapshot(1,1795042260l)));
 var app=new DefaultReloadFaultApp(store);app.osMode=System.DISPLAY_MODE_HIGH_POWER;app.getInitialView();var view=app.view as PbtView;view.onShow();
 for(var i=0;i<3;i+=1){view.onUpdate(new PbtGraphics());if(view.timers.size()>0){view.timers[view.timers.size()-1].fire();}}
 Test.assert(view.canForegroundWork());view.fakeMode=System.DISPLAY_MODE_LOW_POWER;view.onEnterSleep();view.fakeMode=System.DISPLAY_MODE_HIGH_POWER;view.onExitSleep();
 app.failReload=true;view.onUpdate(new PbtGraphics());view.timers[view.timers.size()-1].fire();
 Test.assertMessage(!view.canForegroundWork(),"default app loader must report failure to its retry owner");
 app.failReload=false;view.onUpdate(new PbtGraphics());view.timers[view.timers.size()-1].fire();Test.assert(view.canForegroundWork()&&view.context!=null);app.onStop(null);return true;
}
