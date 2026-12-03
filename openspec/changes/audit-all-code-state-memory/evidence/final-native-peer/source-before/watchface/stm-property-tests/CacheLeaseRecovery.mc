import Toybox.Lang;import Toybox.Test;import Toybox.Complications;
(:test,:typecheck(false)) function malformedPublisherStampDoesNotFreezeValidUpdates(logger){
 for(var mutation=0;mutation<4;mutation+=1){
  var store=new PbtMemoryStore();var disk=new NativeTrustedStore(store,"https://pbt.invalid");Test.assert(disk.save(pbtSnapshot(10,1795042260l)));
  var marker=store.values[disk.activeKey()];marker["publisher"]=[42,"invalid",[],{"generation"=>"bad"}][mutation];
  Test.assertMessage(!disk.save(pbtSnapshot(9,1795042200l)),"recover complete slot floor before accepting stale candidate");
  Test.assertMessage(disk.save(pbtSnapshot(11,1795042320l)),"malformed summary must not freeze newer valid response");
  Test.assert(new NativeTrustedStore(store,"https://pbt.invalid").load()[1]["generation"]==11);
 }
 return true;
}
(:test,:typecheck(false)) function foreignPointerCannotBlockCurrentSource(logger){
 var store=new PbtMemoryStore();var disk=new NativeTrustedStore(store,"https://pbt.invalid");Test.assert(disk.save(pbtSnapshot(99,1795042260l)));
 var marker=store.values[disk.activeKey()];marker["base"]="https://foreign.invalid";
 Test.assertMessage(disk.save(pbtSnapshot(1,1795042320l)),"foreign pointer cannot supply current-source publisher floor");return true;
}
(:test,:typecheck(false)) class PartialEffectApi extends PbtComplicationApi {
 var held=[];var failAcquire=false;var failRelease=false;var callback=null;
 function register(cb){callback=cb;PbtComplicationApi.register(cb);}
 function subscribe(id){subscriptions+=1;held.add(id);if(failAcquire){throw new Lang.InvalidValueException("subscribe failed after acquisition");}return true;}
 function unsubscribe(id){unsubscriptions+=1;if(failRelease){throw new Lang.InvalidValueException("unsubscribe failed before release");}var remaining=[];for(var i=0;i<held.size();i+=1){if(!held[i].equals(id)){remaining.add(held[i]);}}held=remaining;}
}
(:test,:typecheck(false)) class PartialEffectFields extends PbtSelectedFields {
 function initialize(){PbtSelectedFields.initialize();fakeApi=new PartialEffectApi();api=fakeApi;}
}
(:test,:typecheck(false)) function failedSubscriptionReleasesPossibleAcquisition(logger){
 var fields=new PartialEffectFields();fields.fakeApi.failAcquire=true;fields.start(["custom1","custom2","custom3","custom4"],fields.method(:callback));fields.stop();
 Test.assertMessage(fields.fakeApi.held.size()==0,"failed subscribe may acquire before throwing and must release its lease");return true;
}
(:test,:typecheck(false)) function failedSubscriptionReleaseRetainsRetryOwnership(logger){
 var fields=new PartialEffectFields();fields.start(["custom1","custom2","custom3","custom4"],fields.method(:callback));fields.fakeApi.failRelease=true;fields.stop();
 Test.assert(fields.fakeApi.held.size()==4&&!fields.active());fields.fakeApi.failRelease=false;fields.stop();
 Test.assertMessage(fields.fakeApi.held.size()==0,"failed release must stay owned for next lifecycle cleanup");return true;
}

(:test,:typecheck(false)) function releasedPacketRetainsAcceptedPublisherFloor(logger){
 var cache=new NativeCache("https://pbt.invalid",new PbtMemoryStore());Test.assert(cache.acceptDurable(new NativeTrustedPacket(pbtSnapshot(10,1795042260l))));
 cache.packet=null;
 Test.assertMessage(!cache.acceptDurable(new NativeTrustedPacket(pbtSnapshot(9,1795042200l))),"full packet release must not erase the accepted ordering floor");
 Test.assert(cache.acceptDurable(new NativeTrustedPacket(pbtSnapshot(11,1795042320l))));return true;
}
(:test,:typecheck(false)) function repairedPointerTokenStillAdmitsNewPublisher(logger){
 var store=new PbtMemoryStore();var disk=new NativeTrustedStore(store,"https://pbt.invalid");Test.assert(disk.save(pbtSnapshot(10,1795042260l)));
 var app=new PbtForegroundApp(store);app.getInitialView();app.performReload();var view=app.view as PbtView;view.onShow();view.onUpdate(new PbtGraphics());
 var sequence=store.values[disk.activeKey()]["sequence"];store.values[disk.activeKey()]="corrupt";
 Test.assert(disk.save(pbtSnapshot(11,1795042320l)));Test.assert(store.values[disk.activeKey()]["sequence"]==sequence);
 app.onBackgroundData({});Test.assertMessage(view.context.displayTarget==1795042320l,"numeric token collision must not hide a newer repaired snapshot");app.onStop(null);return true;
}
