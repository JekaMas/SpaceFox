import Toybox.Lang;import Toybox.Test;import Toybox.System;import Toybox.Complications;
(:test,:typecheck(false)) class EntryFaultView extends PbtView {
 var failMode=false;var failPaint=false;
 function initialize(){PbtView.initialize();}
 function deviceMode() as System.DisplayMode {if(failMode){throw new Lang.InvalidValueException("injected mode read");}return fakeMode;}
 function applyPixelRest(dc) as Void {if(failPaint){throw new Lang.InvalidValueException("injected mask draw");}}
}
(:test,:typecheck(false)) class EntryLayoutFaultView extends EntryFaultView {
 function initialize(){EntryFaultView.initialize();}
 function onLayout(dc) as Void {SpaceFoxView.onLayout(dc);}
}
(:test,:typecheck(false)) function viewEntryFaultsAreContained(logger){
 var escaped=[];
 for(var event=0;event<6;event+=1){var view=event==5?new EntryLayoutFaultView():new EntryFaultView();if(event!=0){view.onShow();}view.failMode=true;
  try{if(event==0){view.onShow();}else if(event==1){view.onEnterSleep();}else if(event==2){view.onExitSleep();}else if(event==3){view.onUpdate(new PbtGraphics());}else if(event==4){view.fieldsChanged(new Complications.Id(2));}else{view.onLayout(new PbtGraphics());}}catch(e){escaped.add(event);}
  view.failMode=false;view.onHide();view.onShow();Test.assert(view.visible());view.onHide();
 }
 var paint=new EntryFaultView();paint.onShow();paint.failPaint=true;try{paint.onUpdate(new PbtGraphics());}catch(e){escaped.add(6);}paint.failPaint=false;paint.onHide();
 logger.debug("ENTRY_FAULT escaped="+escaped);Test.assertMessage(escaped.size()==0,"OS entry faults must be contained");return true;
}
(:test,:typecheck(false)) class EntryFaultApp extends PbtForegroundApp {
 var failMode=false;
 function initialize(){PbtForegroundApp.initialize(new PbtMemoryStore());}
 function currentDisplayMode() as System.DisplayMode {if(failMode){throw new Lang.InvalidValueException("injected app mode read");}return osMode;}
}
(:test,:typecheck(false)) function appEntryModeFaultsAreContained(logger){
 var escaped=[];
 for(var event=0;event<3;event+=1){var app=new EntryFaultApp();app.getInitialView();app.view.onShow();app.failMode=true;
  try{if(event==0){app.onDisplayModeChanged();}else if(event==1){app.onBackgroundData({});}else{app.onSettingsChanged();}}catch(e){escaped.add(event);}
  app.failMode=false;app.onDisplayModeChanged();Test.assert(app.view.visible());app.onStop(null);
 }
 logger.debug("APP_ENTRY_FAULT escaped="+escaped);Test.assertMessage(escaped.size()==0,"app display observation faults must be contained");return true;
}
(:test,:typecheck(false)) class ExitFaultService extends FailingCallbackService {
 function initialize(){FailingCallbackService.initialize();}
 function nowMillis() as Number {return 0;}
 function leave() as Void {exits+=1;throw new Lang.InvalidValueException("injected persistent background IPC failure");}
}
(:test,:typecheck(false)) function terminalExitFaultDoesNotEscapeAndNextSessionRecovers(logger){
 var service=new ExitFaultService();service.startDeadline();service.flight.begin();var escaped=false;
 try{service.finish();}catch(e){escaped=true;}
 Test.assertMessage(!escaped&&service.flight.finished()&&service.exits==1&&service.rearms==1,"terminal IPC failure must retain terminal ownership and future wake");
 Test.assert(service.startDeadline()&&service.flight.canStart());return true;
}

(:test,:typecheck(false)) function modeFailureQueuesVolatileUntilNextObservedFrame(logger){
 var app=new EntryFaultApp();app.getInitialView();app.view.onShow();app.failMode=true;
 app.onBackgroundData({"base"=>"https://pbt.invalid","volatileSnapshot"=>pbtSnapshot(2,1795042320l)});
 Test.assert(app.feed!=null&&app.feed.pendingVolatile!=null&&app.view.context==null);
 app.failMode=false;app.onDisplayModeChanged();app.performReload();
 Test.assert(app.feed.pendingVolatile==null&&app.view.context!=null&&app.view.context.displayTarget==1795042320l);app.onStop(null);return true;
}

(:test,:typecheck(false)) class MenuFaultItem {
 function getId(){throw new Lang.InvalidValueException("injected menu event item failure");}
}
(:test,:typecheck(false)) class MenuFaultPropertyPort {
 var fail=false;var writes=0;var value=null;
 function write(key,next){if(fail){throw new Lang.InvalidValueException("injected property write failure");}writes+=1;value=next;}
}
(:test,:typecheck(false)) class MenuFaultOwner {
 var fail=false;var calls=0;
 function onSettingsChanged(){calls+=1;if(fail){throw new Lang.InvalidValueException("injected settings application failure");}}
}
(:test,:typecheck(false)) class MenuTeardownFailureView extends PbtView {
 function initialize(){PbtView.initialize();}
 function releaseForSettings() as Void {onHide();throw new Lang.InvalidValueException("injected settings teardown failure");}
}
(:test,:typecheck(false)) class MenuEntryFaultApp extends PbtForegroundApp {
 var frameRequests=0;
 function initialize(){PbtForegroundApp.initialize(new PbtMemoryStore());}
 function requestForegroundFrame() as Void {frameRequests+=1;}
}
(:test,:typecheck(false)) function settingsEventFailuresAreContainedAndRetryable(logger){
 var owner=new MenuFaultOwner();var item=new MenuFaultItem();
 var delegates=[new SettingsRootDelegate(owner,null),new SettingsChoiceDelegate(owner,1,null),new SettingsFieldDelegate(owner,1),new SettingsFieldPageDelegate(owner,1,0)];
 var escaped=0;for(var i=0;i<delegates.size();i+=1){try{delegates[i].onSelect(item);}catch(e){escaped+=1;}}
 Test.assertMessage(escaped==0,"menu selection errors must remain inside SDK event boundary");
 var port=new MenuFaultPropertyPort();port.fail=true;Test.assert(!SettingsMenu.applyWithPorts(owner,"Field1",2,port)&&port.writes==0&&owner.calls==0);
 port.fail=false;owner.fail=true;Test.assert(!SettingsMenu.applyWithPorts(owner,"Field1",2,port)&&port.writes==1&&owner.calls==1);
 owner.fail=false;Test.assert(SettingsMenu.applyWithPorts(owner,"Field1",2,port)&&port.writes==2&&owner.calls==2&&port.value==2);
 var app=new MenuEntryFaultApp();var view=new MenuTeardownFailureView();app.view=view;view.onShow();
 Test.assert(app.getSettingsView()==null&&!view.visible()&&app.frameRequests==1);view.onShow();Test.assert(view.visible());app.onStop(null);return true;
}
