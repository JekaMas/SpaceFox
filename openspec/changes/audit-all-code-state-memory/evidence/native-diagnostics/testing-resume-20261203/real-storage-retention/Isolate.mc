import Toybox.Lang;import Toybox.Test;import Toybox.System;import Toybox.Application;
(:test,:typecheck(false)) function actualStoredClosureLifetimes(logger){
 // The manifest owns the disposable test UUID. Production Storage is separate.
 Application.Storage.clearValues();var known=new AssetBatchTrace();
 try{for(var i=0;i<16000;i+=1){
  var store=new NativeStore();
  for(var j=0;j<4;j+=1){store.remove("sf.obj."+known.refs[j]["sha256"]);}
  store.remove("sf.objects");store.remove("sf.batch.head");store.remove("sf.batch.pending");store.remove("sf.batch.refs");
  var batch=new NativeBatch(store,"https://assets.test");Test.assert(batch.select(known.bridge()));
  for(var j=0;j<4;j+=1){Test.assert(batch.immutable.put(known.refs[j],known.values[j]));}
  Test.assert(batch.next()==null&&batch.state==batch.COMPLETE);batch=null;store=null;
  if(i%2000==0){logger.debug("REAL_STORED "+i+" used="+System.getSystemStats().usedMemory);}
 }}finally{Application.Storage.clearValues();}return true;
}
