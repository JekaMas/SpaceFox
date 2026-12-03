import Toybox.Lang;import Toybox.Test;import Toybox.System;
(:test,:typecheck(false)) function alternatingHashSequence(logger){
 var known=new AssetBatchTrace();var order=[0,2,3,1,0,1,2,3,0,1,2,3,0,1,2,3];
 for(var i=0;i<20000;i+=1){
  for(var j=0;j<order.size();j+=1){var index=order[j];var h=new NativeWireHash();h.put(known.values[index]);var result=h.digest();Test.assert(result.equals(known.refs[index]["sha256"])&&h.count==known.values[index].length());h=null;result=null;}
  if(i%2000==0){logger.debug("HASH_SEQUENCE cycles="+i+" used="+System.getSystemStats().usedMemory);}
 }
 return true;
}
