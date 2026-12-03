import Toybox.Lang;
import Toybox.Test;

// Storage faults are explicit events. No Application.Storage or external time is used.
(:test,:typecheck(false)) class AssetEventStore {
 var data={};var failRead=false;var failWrite=false;var reads=0;var writes=0;
 function headCopy(value){return value instanceof Dictionary?{"base"=>value["base"],"catalogDigest"=>value["catalogDigest"],"transfer"=>value["transfer"],"pending"=>value["pending"],"serial"=>value["serial"]}:value;}
 function read(key){reads+=1;if(failRead){throw new Lang.InvalidValueException("asset read event");}return key.equals("sf.batch.head")?headCopy(data[key]):data[key];}
 function write(key,value){writes+=1;if(failWrite){throw new Lang.InvalidValueException("asset write event");}data[key]=key.equals("sf.batch.head")?headCopy(value):value;}
 function remove(key){writes+=1;if(failWrite){throw new Lang.InvalidValueException("asset remove event");}data.remove(key);}
}
(:test,:typecheck(false)) function assetRef(raw,kind){var h=new NativeWireHash();h.put(raw);var digest=h.digest();return {"path"=>(kind==1?"rasters/":"descriptors/")+digest+(kind==1?".sfr":".json"),"sha256"=>digest,"decodedBytes"=>h.count};}
(:test,:typecheck(false)) class AssetBatchTrace {
 var store;var batch;var refs;var values;var present=[false,false,false,false];var selected=false;var lastSerial=0;var base="https://assets.test";var trace=[];
 var coverage={"select"=>0,"request"=>0,"complete"=>0,"valid_put"=>0,"invalid_put"=>0,"restart"=>0,"corrupt"=>0,"read_fault"=>0,"write_fault"=>0,"write_noop"=>0,"recovery"=>0,"terminal_cleanup"=>0};
 function initialize(){
  // Independently computed SHA-256 identities. Fresh input strings preserve
  // decoded-response ownership without using the checksum SUT as its oracle.
  store=new AssetEventStore();
  values=["{}","{\"objects\":[[1,\"7692c3ad3540bb803c020b3aee66cd8887123234ea0c6e7143c0add73ff431ed\",3],[1,\"3fc4ccfe745870e2c0d99f71f30ff0656c8dedd41cc1d7d3d376b0dbe685e2f3\",3]]}","one","two"];
  values[1] = ("x"+values[1]).substring(1,values[1].length()+1);
  refs=[];
  refs.add({"path"=>("x"+"wire3/catalogs/44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a.json").substring(1,85),"sha256"=>("x"+"44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a").substring(1,65),"decodedBytes"=>null});
  refs.add({"path"=>("x"+"descriptors/f5bfe1beeacb17195123ad614e7e9f0f5cb04bcf2d23fb909cff40b3e228fae9.json").substring(1,82),"sha256"=>("x"+"f5bfe1beeacb17195123ad614e7e9f0f5cb04bcf2d23fb909cff40b3e228fae9").substring(1,65),"decodedBytes"=>159});
  refs.add({"path"=>("x"+"rasters/7692c3ad3540bb803c020b3aee66cd8887123234ea0c6e7143c0add73ff431ed.sfr").substring(1,77),"sha256"=>("x"+"7692c3ad3540bb803c020b3aee66cd8887123234ea0c6e7143c0add73ff431ed").substring(1,65),"decodedBytes"=>3});
  refs.add({"path"=>("x"+"rasters/3fc4ccfe745870e2c0d99f71f30ff0656c8dedd41cc1d7d3d376b0dbe685e2f3.sfr").substring(1,77),"sha256"=>("x"+"3fc4ccfe745870e2c0d99f71f30ff0656c8dedd41cc1d7d3d376b0dbe685e2f3").substring(1,65),"decodedBytes"=>3});
  batch=new NativeBatch(store,base);
 }
 function expected(){if(!selected){return -1;}for(var i=0;i<4;i+=1){if(!present[i]){return i;}}return -1;}
 function missingReference(got){
  if(got==null){return false;}for(var i=0;i<4;i+=1){if(!present[i]&&got["sha256"].equals(refs[i]["sha256"])&&got["path"].equals(refs[i]["path"])&&got["decodedBytes"]==refs[i]["decodedBytes"]){return present[0]||i==0;}}return false;
 }
 function bridge(){return {"catalogDigest"=>refs[0]["sha256"],"transfer"=>refs[1]};}
 function matches(got){return expected()<0?got==null:missingReference(got);}
 function observe(seed,index){
  var wanted=expected();var got=batch.next();
  ownerCheck(batch.state!=batch.FAILED&&matches(got),"asset-next",seed,index,trace,wanted,got);
  if(wanted<0&&selected){coverage["complete"]+=1;var head=store.read("sf.batch.head");ownerCheck(head["pending"]==false&&head["serial"]>=lastSerial,"asset-complete",seed,index,trace,lastSerial,head);lastSerial=head["serial"];}
  else if(wanted>=0){coverage["request"]+=1;ownerCheck(batchPending(new NativeTransfer(base,store)),"asset-pending",seed,index,trace,true,false);}
 }
 function step(event,arg,seed,index){
  trace.add([event,arg]);ownerCheck(trace.size()==index+1,"asset-trace-bound",seed,index,trace,index+1,trace.size());
  if(event==0){batch.select(bridge());selected=true;coverage["select"]+=1;}
  else if(event==1){observe(seed,index);}
  else if(event==2){ownerCheck(batch.immutable.put(refs[arg],values[arg]),"asset-put",seed,index,trace,true,false);present[arg]=true;coverage["valid_put"]+=1;}
  else if(event==3){ownerCheck(!batch.immutable.put(refs[arg],values[arg]+"bad"),"asset-reject",seed,index,trace,false,true);coverage["invalid_put"]+=1;}
  else if(event==4){batch=new NativeBatch(store,base);coverage["restart"]+=1;}
  else if(event==5){store.data["sf.obj."+refs[arg]["sha256"]]="corrupt";present[arg]=false;coverage["corrupt"]+=1;}
  else if(event==6){store.failRead=true;var failed=false;try{batch.next();}catch(e){failed=true;}store.failRead=false;ownerCheck(failed||batch.state==batch.FAILED||!selected,"asset-read-fault",seed,index,trace,true,failed);coverage["read_fault"]+=1;}
  else if(event==7){store.failWrite=true;var failed=false;try{failed=!batch.immutable.put(refs[arg],values[arg]);}catch(e){failed=true;}store.failWrite=false;ownerCheck(present[arg]||failed,"asset-write-fault",seed,index,trace,true,failed);if(failed){coverage["write_fault"]+=1;}else{coverage["write_noop"]+=1;}}
  else{batch=new NativeBatch(store,base);observe(seed,index);coverage["recovery"]+=1;}
  // Every event ends at an observable current owner boundary. Invalid payloads
  // never create accepted content, and a fresh scanner agrees with the model.
  var fresh=new NativeBatch(store,base);var wanted=expected();var got=fresh.next();
  ownerCheck(fresh.state!=fresh.FAILED&&matches(got),"asset-after-event",seed,index,trace,wanted,got);
 }
 function finish(seed,index){for(var i=0;i<4;i+=1){step(2,i,seed,index+i);}observe(seed,index+4);var first=store.read("sf.batch.head")["serial"];observe(seed,index+5);ownerCheck(first==store.read("sf.batch.head")["serial"],"asset-duplicate",seed,index,trace,first,store.read("sf.batch.head")["serial"]);// End this isolated storage/service fixture explicitly. No borrowed scanner
 // or persisted test row may retain the prior trace into the next seed.
 batch.head=null;batch.refs=null;batch.immutable=null;batch.store=null;batch=null;store.data={};store=null;refs=null;values=null;trace=[];
 ownerCheck(batch==null&&store==null&&refs==null&&values==null&&trace.size()==0,"asset-terminal",seed,index,trace,true,false);coverage["terminal_cleanup"]+=1;var keys=coverage.keys();for(var i=0;i<keys.size();i+=1){ownerCheck(coverage[keys[i]]>0,"asset-coverage",seed,index,trace,keys[i],coverage[keys[i]]);}recordCoverage(coverage);}
}
(:test,:typecheck(false)) function runGeneratedAssetBatch(firstSeed,count){
 var events=0;
 for(var seed=firstSeed;seed<firstSeed+count;seed+=1){var run=new AssetBatchTrace();var rng=new OwnerRandom(seed);var prefix=[0,1,6,7,3,4,8,2,2,2,2,1,7,5,8];
  var size=prefix.size()+16+rng.draw(33);
  for(var i=0;i<size;i+=1){var event=i<prefix.size()?prefix[i]:rng.draw(9);var arg=i>=7&&i<=10?i-7:rng.draw(4);run.step(event,arg,seed,i);events+=1;}
  run.finish(seed,size);events+=6;
 }return events;
}
(:test,:typecheck(false)) function generatedAssetBatch(logger){var n=runGeneratedAssetBatch(1,64);logger.debug("GENERATED_ASSET_BATCH seeds=64 events="+n+" after_each=true end=true");return true;}
(:test,:typecheck(false)) class PrematureAssetBatch extends NativeBatch {
 function initialize(store,base){NativeBatch.initialize(store,base);}
 function next(){return null;}
}
(:test,:typecheck(false)) function assetBatchRejectsPrematureCompletion(logger){
 var run=new AssetBatchTrace();run.batch=new PrematureAssetBatch(run.store,run.base);run.batch.select(run.bridge());run.selected=true;
 Test.assertMessage(!run.matches(run.batch.next()),"asset oracle must reject suppressed request");return true;
}
(:test,:typecheck(false)) function assetIndexFuzzAndRecovery(logger){
 var batch=new NativeBatch(new AssetEventStore(),"https://assets.test");var raw="{\"objects\":[[1,\"";var digest="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";raw+=digest+"\",3]]}";var count=0;
 for(var end=0;end<raw.length()-1;end+=1){var rejected=false;try{batch.parseIndex(raw.substring(0,end));}catch(e){rejected=true;}Test.assertMessage(rejected,"incomplete asset index end="+end);count+=1;}
 var invalid=["{\"objects\":[[2,\""+digest+"\",3]]}","{\"objects\":[[1,\""+digest+"\",0]]}","{\"objects\":[[1,\""+digest+"\",4097]]}","{\"objects\":[[1,\""+digest+"\",3],[1,\""+digest+"\",3]]}"];
 for(var i=0;i<invalid.size();i+=1){var rejected=false;try{batch.parseIndex(invalid[i]);}catch(e){rejected=true;}Test.assert(rejected);count+=1;}
 var rows=batch.parseIndex(raw);Test.assert(rows.size()==1&&rows[0][0]==1&&rows[0][1].equals(digest)&&rows[0][2]==3);logger.debug("ASSET_INDEX_FUZZ refusals="+count+" recovery=true");return true;
}

(:test,:typecheck(false)) function assetTraceFixturesAreIsolated(logger){
 var first=new AssetBatchTrace();var next=new AssetBatchTrace();first.trace.add([1,0]);first.present[0]=true;first.coverage["select"]=7;first.store.data["isolation"]=true;
 Test.assert(next.trace.size()==0&&!next.present[0]&&next.coverage["select"]==0&&next.store.data["isolation"]==null);return true;
}

(:test,:typecheck(false)) function assetStorageFaultsRecoverRepeatedly(logger){
 var run=new AssetBatchTrace();Test.assert(run.batch.select(run.bridge()));
 for(var i=0;i<2048;i+=1){
  run.store.failRead=true;Test.assert(run.batch.immutable.raw(run.refs[0])==null);Test.assert(run.batch.next()==null&&run.batch.state==run.batch.FAILED);
  run.store.failRead=false;run.store.failWrite=true;Test.assert(!run.batch.immutable.put(run.refs[0],run.values[0]));run.store.failWrite=false;
 }
 for(var i=0;i<4;i+=1){Test.assert(run.batch.immutable.put(run.refs[i],run.values[i]));}
 Test.assert(run.batch.next()==null&&run.batch.state==run.batch.COMPLETE);logger.debug("ASSET_STORAGE_FAULTS cycles=2048 recovered=true");return true;
}
(:test,:typecheck(false)) function assetBatchMalformedIndexStateRecovers(logger){
 var run=new AssetBatchTrace();Test.assert(run.batch.immutable.put(run.refs[0],run.values[0]));var bad="{\"objects\":[[2,\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",3]]}";var ref=assetRef(bad,0);Test.assert(run.batch.immutable.put(ref,bad));
 Test.assert(run.batch.select({"catalogDigest"=>run.refs[0]["sha256"],"transfer"=>ref}));
 for(var i=0;i<2048;i+=1){Test.assert(run.batch.next()==null&&run.batch.state==run.batch.FAILED);}
 Test.assert(run.batch.select(run.bridge()));for(var i=1;i<4;i+=1){Test.assert(run.batch.immutable.put(run.refs[i],run.values[i]));}
 Test.assert(run.batch.next()==null&&run.batch.state==run.batch.COMPLETE);return true;
}
(:test,:typecheck(false)) function assetReferenceOracleRejectsPathAndSize(logger){
 var run=new AssetBatchTrace();Test.assert(run.batch.select(run.bridge()));run.selected=true;var ref=run.batch.next();Test.assert(run.matches(ref));
 ref["path"]="rasters/wrong.sfr";Test.assert(!run.matches(ref));ref["path"]=run.refs[0]["path"];ref["decodedBytes"]=3;Test.assert(!run.matches(ref));return true;
}

(:test,:typecheck(false)) function fillAssetIndex(owner,store,logger,large){
 var refs=[];var active=[];var pending=[];var peak=0;var padding="";for(var j=0;j<(large?128:1);j+=1){padding+="0123456789abcdef";}
 for(var i=0;i<84;i+=1){var value=i.toString()+padding;var ref=assetRef(value,0);refs.add(ref);}
 for(var i=0;i<42;i+=1){active.add([0,refs[i]["sha256"],refs[i]["decodedBytes"]]);pending.add(refs[i+42]);}
 store.write("sf.raster.active",{"base"=>"https://index.test","catalogDigest"=>refs[0]["sha256"],"refs"=>active});
 store.write("sf.batch.head",{"base"=>"https://index.test","catalogDigest"=>refs[42]["sha256"],"transfer"=>refs[43],"pending"=>true,"serial"=>0});
 store.write("sf.batch.refs",{"base"=>"https://index.test","catalogDigest"=>refs[42]["sha256"],"transferDigest"=>refs[43]["sha256"],"refs"=>pending});
 for(var i=0;i<84;i+=1){Test.assertMessage(owner.put(refs[i],i.toString()+padding),"both current asset closures must fit index="+i);var used=Toybox.System.getSystemStats().usedMemory;if(used>peak){peak=used;}}
 for(var i=0;i<84;i+=1){Test.assert(owner.raw(refs[i])!=null);}
 var packed=store.read("sf.objects");Test.assert(packed instanceof String&&packed.length()==84*68);
 logger.debug("ASSET_INDEX entries=84 packedChars="+packed.length()+" observedUsedPeak="+peak);return refs;
}
(:test,:typecheck(false)) function assetIndexRetainsActiveAndPendingClosures(logger){
 var store=new AssetEventStore();var owner=new NativeImmutable(store);var refs=fillAssetIndex(owner,store,logger,false);
 var older=refs[0]["sha256"];store.write("sf.raster.recovery",{"refs"=>[[0,"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",1]]});Test.assert(!owner.protectedHashes().hasKey("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"));
 store.data["sf.batch.refs"]["transferDigest"]="stale";Test.assert(!owner.protectedHashes().hasKey(refs[83]["sha256"]));Test.assert(owner.protectedHashes().hasKey(older));return true;
}
(:test,:typecheck(false)) function assetIndexCompactsInstalledRowsAndRetriesWrite(logger){
 var store=new AssetEventStore();var ref=assetRef("installed",0);store.write("sf.objects",[[ref["sha256"],ref["decodedBytes"]]]);store.write("sf.obj."+ref["sha256"],"installed");var owner=new NativeImmutable(store);var next=assetRef("next",0);
 store.failWrite=true;Test.assert(!owner.put(next,"next"));store.failWrite=false;Test.assert(owner.put(next,"next"));Test.assert(store.read("sf.objects") instanceof String);Test.assert(owner.raw(ref).equals("installed")&&owner.raw(next).equals("next"));return true;
}
(:test,:typecheck(false)) class SilentAssetWriteStore extends AssetEventStore {
 var fault=0;
 function write(key,value){
  if(key.find("sf.obj.")==0){
   if(fault==0){return;}
   if(fault==1){value="changed";}
   else if(fault==2){value=7;}
   else if(fault==3){value=[];}
  }
  AssetEventStore.write(key,value);
 }
}
(:test,:typecheck(false)) function assetReadbackRejectsSilentMutation(logger){
 var ref=assetRef("payload",0);
 for(var fault=0;fault<4;fault+=1){
  var store=new SilentAssetWriteStore();store.fault=fault;
  var owner=new NativeImmutable(store);
  Test.assertMessage(!owner.put(ref,"payload"),"unwritten or changed object must remain unaccepted");
  store.fault=4;
  Test.assert(owner.put(ref,"payload")&&owner.raw(ref).equals("payload"));
 }
 return true;
}
(:test,:typecheck(false)) function nativePackedIndexStorageBudget(logger){
 // The test application uses its disposable UUID. Only this SDK resource
 // observation uses real simulator Storage; generated traces use fake ports.
 Toybox.Application.Storage.clearValues();try{var store=new NativeStore();fillAssetIndex(new NativeImmutable(store),store,logger,true);}finally{Toybox.Application.Storage.clearValues();}return true;
}

// Actual SDK resource observations complement the event model's fake storage.
(:test,:typecheck(false)) function completeAssetMemoryFixture(){
 var run=new AssetBatchTrace();
 Test.assert(run.batch.select(run.bridge()));
 for(var j=0;j<4;j+=1){Test.assert(run.batch.immutable.put(run.refs[j],run.values[j]));}
 Test.assert(run.batch.next()==null&&run.batch.state==run.batch.COMPLETE);
 run.batch=null;run.store.data={};run.store=null;run.refs=null;run.values=null;
}
(:test,:typecheck(false)) function assetClosuresStayWithinWatchHeap(logger){
 for(var warm=0;warm<1024;warm+=1){completeAssetMemoryFixture();}
 var baseline=Toybox.System.getSystemStats().usedMemory;var peak=baseline;
 // A completed fixture may not accumulate an entire FR165 watchface heap.
 // This is a relative SDK regression bound, not a limit on accepted asset data.
 for(var i=0;i<8192;i+=1){
  completeAssetMemoryFixture();
  if(i%256==0){
   var used=Toybox.System.getSystemStats().usedMemory;if(used>peak){peak=used;}
   Test.assertMessage(used-baseline<131072,"completed asset closure memory grows at cycle "+i);
  }
 }
 var finalMemory=Toybox.System.getSystemStats().usedMemory;
 Test.assert(finalMemory-baseline<131072);
 logger.debug("ASSET_CLOSURE_MEMORY cycles=9216 baseline="+baseline+" final="+finalMemory+" peak="+peak+" relativeBudget=131072");
 return true;
}
(:test,:typecheck(false)) class FailingImmutableChecksumWire {
 var count=0;var buffer="";var fault;
 function initialize(kind){fault=kind;}
 function put(value){if(fault==0){throw new Lang.InvalidValueException("checksum update fault");}buffer=value;count=value.length();}
 function digest(){throw new Lang.InvalidValueException("checksum digest fault");}
}
(:test,:typecheck(false)) function immutableChecksumFailureRecovers(logger){
 try{
  for(var fault=0;fault<2;fault+=1){
   NativeImmutableChecksum.release();
   NativeImmutableChecksum.wire=new FailingImmutableChecksumWire(fault);
   var run=new AssetBatchTrace();
   Test.assert(!run.batch.immutable.put(run.refs[0],run.values[0]));
   Test.assert(NativeImmutableChecksum.wire==null);
   Test.assert(run.batch.immutable.put(run.refs[0],run.values[0]));
   Test.assert(run.batch.immutable.raw(run.refs[0]).equals(run.values[0]));
  }
 }finally{NativeImmutableChecksum.release();}
 return true;
}
(:test,:typecheck(false)) function immutableChecksumReleasedOnAppStop(logger){
 NativeImmutableChecksum.measure("{}");
 var weak=NativeImmutableChecksum.wire.weak();
 var app=new SpaceFoxApp();app.onStop(null);
 Test.assert(NativeImmutableChecksum.wire==null&&weak.get()==null);
 var result=NativeImmutableChecksum.measure("two");
 Test.assert(result[0].equals("3fc4ccfe745870e2c0d99f71f30ff0656c8dedd41cc1d7d3d376b0dbe685e2f3")&&result[1]==3);
 NativeImmutableChecksum.release();return true;
}
