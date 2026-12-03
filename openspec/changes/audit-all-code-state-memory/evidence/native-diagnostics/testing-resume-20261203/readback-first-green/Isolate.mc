import Toybox.Lang;import Toybox.Test;import Toybox.System;
(:test,:typecheck(false)) function substringIndexRewrites(logger){
 var known=new AssetBatchTrace();
 for(var i=0;i<20000;i+=1){var index="";
  for(var j=0;j<4;j+=1){var next="";for(var off=0;off<index.length();off+=68){var row=index.substring(off,off+68);var identity=row.substring(0,64);if(!identity.equals(known.refs[j]["sha256"])){next+=row;}}
   var retained="";for(var off=0;off<next.length();off+=68){var row=next.substring(off,off+68);retained+=row;}
   index=retained+known.refs[j]["sha256"]+"0003";
  }Test.assert(index.length()==272);index=null;if(i%4000==0){logger.debug("REWRITE "+i+" used="+System.getSystemStats().usedMemory);}
 }return true;
}
(:test,:typecheck(false)) function storedStringWeak(){var known=new AssetBatchTrace();var weak=[];for(var j=0;j<4;j+=1){Test.assert(known.batch.immutable.put(known.refs[j],known.values[j]));weak.add(known.store.data["sf.objects"].weak());}return weak;}
(:test,:typecheck(false)) function indexedStringReferencesRelease(logger){var refs=storedStringWeak();for(var i=0;i<refs.size();i+=1){logger.debug("INDEX_STRING "+i+" retained="+(refs[i].get()!=null));Test.assert(refs[i].get()==null);}return true;}
(:test,:typecheck(false)) function fixedStoreFourObjects(logger){var known=new AssetBatchTrace();var owner=known.batch.immutable;for(var i=0;i<6000;i+=1){for(var j=0;j<4;j+=1){known.store.data.remove("sf.obj."+known.refs[j]["sha256"]);Test.assert(owner.put(known.refs[j],known.values[j]));}if(i%1000==0){logger.debug("FIXED_FOUR "+i+" used="+System.getSystemStats().usedMemory);}}return true;}
