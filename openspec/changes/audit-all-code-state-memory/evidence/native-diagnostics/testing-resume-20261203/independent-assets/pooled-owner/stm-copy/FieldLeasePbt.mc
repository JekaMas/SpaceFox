import Toybox.Lang;import Toybox.Test;
// The port models physical provider leases independently of SelectedFields.
// Acquisition faults can happen before or after their external effect.
(:test,:typecheck(false)) class LeaseApi extends PbtComplicationApi {
 var held=[];var callback=null;var acquireBefore=false;var acquireAfter=false;var registerFault=0;var cleanupFault=false;
 var observed={"acquire_success"=>0,"acquire_before"=>0,"acquire_after"=>0,"release_success"=>0,"release_failure"=>0,"register_success"=>0,"register_before"=>0,"register_after"=>0,"callback_release_success"=>0,"callback_release_failure"=>0};
 function register(cb){
  if(cb==null){if(cleanupFault){observed["callback_release_failure"]+=1;throw new Lang.InvalidValueException("callback cleanup failure");}callback=null;observed["callback_release_success"]+=1;return;}
  if(registerFault==1){observed["register_before"]+=1;throw new Lang.InvalidValueException("registration before effect");}
  callback=cb;
  if(registerFault==2){observed["register_after"]+=1;throw new Lang.InvalidValueException("registration after effect");}
  observed["register_success"]+=1;
 }
 function subscribe(id){
  if(acquireBefore){observed["acquire_before"]+=1;throw new Lang.InvalidValueException("acquire before effect");}
  var present=false;for(var i=0;i<held.size();i+=1){if(held[i].equals(id)){present=true;}}
  if(!present){held.add(id);}
  if(acquireAfter){observed["acquire_after"]+=1;throw new Lang.InvalidValueException("acquire after effect");}
  observed["acquire_success"]+=1;return true;
 }
 function unsubscribe(id){
  if(cleanupFault){observed["release_failure"]+=1;throw new Lang.InvalidValueException("release before effect");}
  var next=[];for(var i=0;i<held.size();i+=1){if(!held[i].equals(id)){next.add(held[i]);}}held=next;observed["release_success"]+=1;
 }
}
(:test,:typecheck(false)) class LeaseFields extends PbtSelectedFields {
 function initialize(){PbtSelectedFields.initialize();fakeApi=new LeaseApi();api=fakeApi;}
}
(:test,:typecheck(false)) class LostReleaseFields extends LeaseFields {
 function initialize(){LeaseFields.initialize();}
 function rememberRelease(id){}
}
(:test,:typecheck(false)) class FieldLeaseTrace {
 var fields;var active=false;var firstRead=false;var trace=[];var mustAcquire=false;var mustClean=false;
 var coverage={"active_read"=>0,"stopped_read_no"=>0,"terminal_cleanup"=>0};
 function initialize(source){fields=source;}
 function contains(list,id){for(var i=0;i<list.size();i+=1){if(list[i].equals(id)){return true;}}return false;}
 function healthy(){var api=fields.fakeApi;return !api.acquireBefore&&!api.acquireAfter&&api.registerFault==0&&!api.cleanupFault;}
 function command(event,arg){
  trace.add([event,arg]);mustAcquire=false;mustClean=false;
  if(event==0){active=true;firstRead=true;fields.start(["custom1","custom2","custom3","custom4"],fields.method(:callback));mustAcquire=healthy();}
  else if(event==1){active=false;firstRead=false;fields.stop();mustClean=!fields.fakeApi.cleanupFault;if(!fields.fakeApi.cleanupFault&&fields.fakeApi.held.size()==0&&fields.fakeApi.callback==null){coverage["terminal_cleanup"]+=1;}}
  else if(event==2){var reads=fields.fakeApi.gets;var acquisitionOpportunity=active&&!firstRead;if(active){firstRead=false;}fields.read("en");if(active&&fields.fakeApi.gets>reads){coverage["active_read"]+=1;}else if(!active&&fields.fakeApi.gets==reads){coverage["stopped_read_no"]+=1;}mustAcquire=acquisitionOpportunity&&healthy();}
  else if(event==3){fields.fakeApi.acquireBefore=arg%2==1;}
  else if(event==4){fields.fakeApi.acquireAfter=arg%2==1;}
  else if(event==5){fields.fakeApi.registerFault=arg%3;}
  else{fields.fakeApi.cleanupFault=arg%2==1;}
 }
 function matches(){
  var api=fields.fakeApi;
  if(fields.active()!=active||fields.acquiring||fields.releasing||fields.stopping||fields.pendingReleases.size()>4||fields.forbidden!=0){return false;}
  for(var i=0;i<api.held.size();i+=1){var id=api.held[i];if(!contains(fields.subscribed,id)&&!contains(fields.pendingReleases,id)){return false;}}
  for(var i=0;i<fields.subscribed.size();i+=1){var id=fields.subscribed[i];if(!contains(api.held,id)||contains(fields.pendingReleases,id)){return false;}for(var j=i+1;j<fields.subscribed.size();j+=1){if(id.equals(fields.subscribed[j])){return false;}}}
  for(var i=0;i<fields.pendingReleases.size();i+=1){for(var j=i+1;j<fields.pendingReleases.size();j+=1){if(fields.pendingReleases[i].equals(fields.pendingReleases[j])){return false;}}}
  if(api.callback!=null&&!fields.callbackRegistered&&!fields.callbackReleasePending){return false;}
  if(mustAcquire&&(api.held.size()!=4||api.callback==null||fields.subscribed.size()!=4||fields.pendingReleases.size()!=0||fields.callbackReleasePending)){return false;}
  if(mustClean&&(api.held.size()!=0||api.callback!=null||fields.pendingReleases.size()!=0||fields.callbackReleasePending)){return false;}
  return true;
 }
}
(:typecheck(false)) function runGeneratedFieldLease(firstSeed,seedCount){
 var total=0;
 for(var seed=firstSeed;seed<firstSeed+seedCount;seed+=1){
  var random=new OwnerRandom(seed);var run=new FieldLeaseTrace(new LeaseFields());
  var prefix=[[2,0],[0,0],[6,1],[1,0],[0,0],[2,0],[6,0],[2,0],[1,0],[3,1],[0,0],[1,0],[3,0],[4,1],[0,0],[1,0],[4,0],[5,1],[0,0],[1,0],[5,2],[0,0],[1,0],[5,0],[0,0],[2,0],[2,0],[1,0]];
  var count=prefix.size()+16+random.draw(41);
  for(var i=0;i<count;i+=1){var event=i<prefix.size()?prefix[i][0]:random.draw(7);var arg=i<prefix.size()?prefix[i][1]:random.draw(3);run.command(event,arg);ownerCheck(run.matches(),"field-lease",seed,i,run.trace,true,false);total+=1;}
  run.command(3,0);run.command(4,0);run.command(5,0);run.command(6,0);run.command(1,0);ownerCheck(run.matches(),"field-lease-end",seed,count,run.trace,true,false);
  var keys=run.fields.fakeApi.observed.keys();for(var i=0;i<keys.size();i+=1){var key=keys[i];ownerCheck(run.fields.fakeApi.observed[key]>0,"field-lease-effects",seed,count,run.trace,key,run.fields.fakeApi.observed[key]);}recordCoverage(run.fields.fakeApi.observed);
  keys=run.coverage.keys();for(var i=0;i<keys.size();i+=1){var key=keys[i];ownerCheck(run.coverage[key]>0,"field-lease-dispositions",seed,count,run.trace,key,run.coverage[key]);}recordCoverage(run.coverage);
 }
 return total;
}
(:test,:typecheck(false)) function generatedFieldLease(logger){var n=runGeneratedFieldLease(1,64);logger.debug("GENERATED_FIELD_LEASE seeds=64 events="+n+" after_each=true terminal=true physical_ports=fake");return true;}
(:test,:typecheck(false)) function fieldLeaseOracleRejectsForgottenRelease(logger){var run=new FieldLeaseTrace(new LostReleaseFields());run.command(0,0);Test.assert(run.matches());run.command(6,1);run.command(1,0);Test.assertMessage(!run.matches(),"oracle must reject a lost physical cleanup lease");return true;}
