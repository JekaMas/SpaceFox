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
