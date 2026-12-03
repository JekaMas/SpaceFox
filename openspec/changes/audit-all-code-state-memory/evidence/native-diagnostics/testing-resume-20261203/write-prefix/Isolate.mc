import Toybox.Lang;
import Toybox.Test;
import Toybox.System;
(:test,:typecheck(false)) function repeatFreshPrefix(logger,start,count){
 var known=new AssetBatchTrace();
 for(var i=0;i<20000;i+=1){
  var store=new AssetEventStore();var owner=new NativeImmutable(store);
  for(var j=start;j<start+count;j+=1){Test.assert(owner.put(known.refs[j],known.values[j]));}
  owner=null;store=null;
  if(i%2000==0){logger.debug("PREFIX start="+start+" count="+count+" cycles="+i+" used="+System.getSystemStats().usedMemory);}
 }
 return true;
}
(:test,:typecheck(false)) function singleCatalogWriteLifetimes(logger){return repeatFreshPrefix(logger,0,1);}
(:test,:typecheck(false)) function singleTransferWriteLifetimes(logger){return repeatFreshPrefix(logger,1,1);}
(:test,:typecheck(false)) function twoObjectWriteLifetimes(logger){return repeatFreshPrefix(logger,0,2);}
(:test,:typecheck(false)) function stringWeakReferenceKind(logger){
 var value="fixed"+System.getTimer();var weak=value.weak();
 logger.debug("STRING_WEAK null="+(weak==null)+" weakReference="+(weak instanceof WeakReference)+" string="+(weak instanceof String));
 return true;
}
