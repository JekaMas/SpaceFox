import Toybox.Lang;
import Toybox.System;
import Toybox.Test;
// Harness accounting only. Gaps between completed workload calls (including
// trace/progress IO) are not productive property execution.
(:test,:typecheck(false)) class PbtCampaignBudget {
 var productive=0;
 function completed(start,end){Test.assert(end>=start);productive+=end-start;}
}
// Harness monotonic time measures test execution only; every business clock,
// storage, timer and service in the tested owners is independently faked.
(:typecheck(false)) function campaignBatch(owner, seed, count){
 if(owner==0){return runGeneratedDisplayOwners(seed,count);}
 if(owner==1){return runGeneratedRequestOwners(seed,count);}
 if(owner==2){return runGeneratedSceneOwners(seed,count);}
 if(owner==3){return runGeneratedStorageOwners(seed,count);}
 if(owner==4){return runGeneratedTemporalService(seed,count);}
 if(owner==5){return runGeneratedCacheMapOwners(seed,count);}
 if(owner==6){return runGeneratedViewLifecycle(seed,count);}
 if(owner==7){return runGeneratedForegroundDelivery(seed,count);}
 if(owner==8){return runGeneratedSelectedFields(seed,count);}
 if(owner==9){return runGeneratedFitnessOwners(seed,count);}
 if(owner==10){return runGeneratedReminderOwners(seed,count);}
 if(owner==11){return runGeneratedSourceSwitch(seed,count);}
 if(owner==12){return runGeneratedArtLease(seed,count);}
 if(owner==13){return runGeneratedWakeOwner(seed,count);}
 if(owner==14){return runGeneratedServiceFailure(seed,count);}
 if(owner==15){return runGeneratedLifecycleEffects(seed,count);}
 if(owner==16){return runGeneratedFieldLease(seed,count);}
 if(owner==17){return runGeneratedCacheRetention(seed,count);}
 if(owner==18){return runGeneratedAssetBatch(seed,count);}
 Test.assertMessage(false,"unknown campaign owner");return 0;
}
(:test,:typecheck(false)) function campaignPilot(logger){
 PbtMetrics.assertions=0;PbtMetrics.skipped=0;PbtMetrics.coverage={};var first=PbtConfig.FIRST_SEED;var seed=first;var events=0;var batches=0;
 logger.debug("PBT_CAMPAIGN_BEGIN worker="+PbtConfig.WORKER+" owner="+PbtConfig.OWNER+" first="+first+" version="+NativeVersion.BUILD+" native_id="+NativeVersion.ID+" budget_ms="+PbtConfig.DURATION_MS);
 var start=System.getTimer();var budget=new PbtCampaignBudget();var nextReport=60000;
 while(budget.productive<PbtConfig.DURATION_MS){var workStarted=System.getTimer();events+=campaignBatch(PbtConfig.OWNER,seed,8);budget.completed(workStarted,System.getTimer());seed+=8;batches+=1;
  if(budget.productive>=nextReport){logger.debug("PBT_CAMPAIGN_PROGRESS owner="+PbtConfig.OWNER+" next="+seed+" events="+events+" productive_ms="+budget.productive);nextReport+=60000;}}
 var wall=System.getTimer()-start;
 Test.assert(events>0&&seed>first&&budget.productive>=PbtConfig.DURATION_MS&&wall>=budget.productive);
 logger.debug("PBT_CAMPAIGN_COVERAGE "+PbtMetrics.coverage+" assertions="+PbtMetrics.assertions+" skipped="+PbtMetrics.skipped);
 logger.debug("PBT_CAMPAIGN_END worker="+PbtConfig.WORKER+" owner="+PbtConfig.OWNER+" first="+first+" next="+seed+" batches="+batches+" events="+events+" productive_ms="+budget.productive+" wall_ms="+wall);return true;
}
(:test,:typecheck(false)) function campaignBudgetExcludesControlGaps(logger){
 var budget=new PbtCampaignBudget();budget.completed(100,102);budget.completed(1000,1001);
 Test.assertMessage(budget.productive==3,"control gap must not count as productive execution");return true;
}
(:test,:typecheck(false)) function campaignParameterSmoke(logger){
 for(var owner=0;owner<19;owner+=1){var n=campaignBatch(owner,1001+owner*100,8);Test.assertMessage(n>0,"campaign owner had no events");}
 logger.debug("PBT_CAMPAIGN_SMOKE owners=19 seeds_per_owner=8 fresh_seed_per_owner=true after_each=true");return true;
}

// Exact seed reproduction runs the same production seam and independent model.
(:test,:typecheck(false)) function campaignReplay(logger){
 var n=campaignBatch(PbtConfig.OWNER,PbtConfig.FIRST_SEED,1);Test.assert(n>0);
 logger.debug("PBT_REPLAY owner="+PbtConfig.OWNER+" seed="+PbtConfig.FIRST_SEED+" events="+n);return true;
}
