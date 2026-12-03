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
