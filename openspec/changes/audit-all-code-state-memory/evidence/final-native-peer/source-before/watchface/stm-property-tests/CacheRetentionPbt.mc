import Toybox.Lang;import Toybox.Test;
// One publisher epoch/instance, with independent generation and packet/pending
// ownership. Releasing presentation memory must preserve accepted ordering.
(:test,:typecheck(false)) class LostFloorCache extends NativeCache {
 function initialize(store){NativeCache.initialize("https://pbt.invalid",store);}
 function newerPublisher(value,equal){return packet==null||comparePublisher(value,packet.document["publisher"],equal);}
}
(:test,:typecheck(false)) class CacheRetentionTrace {
 var cache;var store;var floor=0;var packet=0;var pending=0;var kind=0;var source=0;var trace=[];var resultMatches=true;
 var coverage={"durable_applied"=>0,"durable_no"=>0,"volatile_applied"=>0,"volatile_no"=>0,"queue_applied"=>0,"queue_no"=>0,"flush_applied"=>0,"flush_no"=>0,"packet_release"=>0,"source_reset"=>0,"floor_retained"=>0,"pending_superseded"=>0};
 function initialize(target){store=new PbtMemoryStore();cache=target==null?new NativeCache("https://pbt.invalid",store):target;}
 function value(generation){return pbtSnapshot(generation,1795042200l+generation*60);}
 function command(event,generation){
  trace.add([event,generation]);resultMatches=true;
  if(event==0||event==1){
   var accepted=event==0?(floor==0||generation>=floor):generation>floor;
   var payload=new NativeTrustedPacket(value(generation));var actual=event==0?cache.acceptDurable(payload):cache.acceptVolatile(payload);resultMatches=actual==accepted;
   if(accepted){floor=generation;packet=generation;kind=event==0?2:1;}
   if(event==0){if(accepted){coverage["durable_applied"]+=1;}else{coverage["durable_no"]+=1;}}
   else{if(accepted){coverage["volatile_applied"]+=1;}else{coverage["volatile_no"]+=1;}}
  }else if(event==2){var accepted=generation>floor&&generation>pending;resultMatches=cache.queueVolatile(value(generation))==accepted;if(accepted){pending=generation;coverage["queue_applied"]+=1;}else{coverage["queue_no"]+=1;}}
  else if(event==3){var chosen=pending>floor?pending:0;if(pending!=0&&chosen==0){coverage["pending_superseded"]+=1;}pending=0;var actual=cache.takeVolatile();var got=actual==null?0:actual[1]["generation"];resultMatches=got==chosen;
   if(chosen!=0){resultMatches=resultMatches&&cache.acceptVolatile(new NativeTrustedPacket(actual));floor=chosen;packet=chosen;kind=1;coverage["flush_applied"]+=1;}else{coverage["flush_no"]+=1;}
  }else if(event==4){packet=0;cache.packet=null;coverage["packet_release"]+=1;if(floor!=0){coverage["floor_retained"]+=1;}}
  else{source+=1;cache=new NativeCache("https://pbt.invalid/source"+source,store);floor=0;packet=0;pending=0;kind=0;coverage["source_reset"]+=1;}
 }
 function matches(){
  var actual=cache.packet==null?0:cache.packet.document["publisher"]["generation"];
  var queued=cache.pendingVolatile==null?0:cache.pendingVolatile[1]["generation"];
  var accepted=cache.publisherFloor==null?0:cache.publisherFloor["generation"];
  return resultMatches&&actual==packet&&queued==pending&&accepted==floor&&cache.ramState==kind&&store.reads==0&&store.writes==0;
 }
}
(:typecheck(false)) function runGeneratedCacheRetention(firstSeed,seedCount){
 var total=0;
 for(var seed=firstSeed;seed<firstSeed+seedCount;seed+=1){var random=new OwnerRandom(seed);var run=new CacheRetentionTrace(null);
  var prefix=[[0,5],[4,0],[0,4],[2,6],[0,7],[3,0],[4,0],[1,6],[2,8],[3,0],[0,8],[2,8],[3,0],[5,0],[0,1],[1,2],[1,2],[0,2]];
  var count=prefix.size()+16+random.draw(41);
  for(var i=0;i<count;i+=1){var event=i<prefix.size()?prefix[i][0]:random.draw(6);var generation=i<prefix.size()?prefix[i][1]:1+random.draw(9);run.command(event,generation);ownerCheck(run.matches(),"cache-retention",seed,i,run.trace,[run.floor,run.packet,run.pending,run.kind],null);total+=1;}
  ownerCheck(run.matches(),"cache-retention-end",seed,count,run.trace,true,false);var keys=run.coverage.keys();for(var i=0;i<keys.size();i+=1){ownerCheck(run.coverage[keys[i]]>0,"cache-retention-coverage",seed,count,run.trace,keys[i],run.coverage[keys[i]]);}recordCoverage(run.coverage);
 }
 return total;
}
(:test,:typecheck(false)) function generatedCacheRetention(logger){var n=runGeneratedCacheRetention(1,64);logger.debug("GENERATED_CACHE_RETENTION seeds=64 events="+n+" after_each=true terminal=true storage=fake");return true;}
(:test,:typecheck(false)) function cacheRetentionOracleRejectsForgottenFloor(logger){var run=new CacheRetentionTrace(new LostFloorCache(new PbtMemoryStore()));run.command(0,5);Test.assert(run.matches());run.command(4,0);Test.assert(run.matches());run.command(0,4);Test.assertMessage(!run.matches(),"cache oracle must reject a forgotten accepted publisher floor");return true;}
