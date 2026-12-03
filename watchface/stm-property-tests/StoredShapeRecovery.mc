import Toybox.Lang;
import Toybox.Test;

// Accidental current-format cell corruption. Valid publisher fixtures and the
// accepted pointer are independent controls for every refusal/recovery case.
(:test,:typecheck(false)) function storedSnapshotCellShapesRecover(logger) {
    var tested=0;
    for(var mutation=0;mutation<12;mutation+=1){
        var store=new PbtMemoryStore();var owner=new NativeTrustedStore(store,"https://stored-shapes.test");
        Test.assert(owner.save(pbtSnapshot(1,1795042260l)));var prior=owner.marker();
        var value=pbtSnapshot(2,1795042320l);
        if(mutation==0){value[1]=7;}
        else if(mutation==1){value[1]=null;}
        else if(mutation==2){value[2]=7;}
        else if(mutation==3){value[3]=7;}
        else if(mutation==4){value[3][20]={};}
        else if(mutation==5){value[1]["generation"]=true;}
        else if(mutation==6){value[6]={"version"=>null};}
        else if(mutation==7){value[6]={"version"=>1,"selection"=>7};}
        else if(mutation==8){value[5]=[7];}
        else if(mutation==9){value[5]=[{"terminal"=>7}];}
        else if(mutation==10){value[2]["near_interval_seconds"]={};}
        else{value[2]["fast_interval_seconds"]=0;}
        var refused=false;
        try{refused=!owner.save(value);}catch(e){refused=true;}
        Test.assertMessage(refused&&owner.marker()==prior,"invalid stored cell must preserve the accepted pointer mutation="+mutation);
        Test.assert(owner.save(pbtSnapshot(3,1795042380l)));
        Test.assert(new NativeTrustedPacket(owner.load()).presentation.displayTarget==1795042380l);
        tested+=1;
    }
    logger.debug("STORED_SNAPSHOT_SHAPES cases="+tested+" pointer_preserved recovery=true");return true;
}
(:test,:typecheck(false)) function malformedStoredPoints(){return [[{},null],[null,null],[true,false],[],["0"],7];}
(:test,:typecheck(false)) function storedPacketPointShapesRecover(logger) {
    var bad=malformedStoredPoints();
    for(var i=0;i<bad.size();i+=1){
        var value=pbtSnapshot(1,1795042260l);value[3][9]=bad[i];var refused=false;var packet=null;
        try{packet=new NativeTrustedPacket(value);}catch(e){refused=true;}
        Test.assertMessage(!refused&&packet.presentation.point==null&&packet.presentation.displayTarget==1795042260l,"invalid optional point becomes unavailable while facts survive mutation="+i);
        var healthy=new NativeTrustedPacket(pbtSnapshot(1,1795042260l));
        Test.assert(healthy.presentation.point!=null&&healthy.presentation.displayTarget==1795042260l);
    }
    logger.debug("STORED_PACKET_POINTS cases="+bad.size()+" recovery=true");return true;
}
(:test,:typecheck(false)) function storedUpcomingPointShapesRecover(logger) {
    var bad=malformedStoredPoints();var base="https://stored-shapes.test";
    for(var i=0;i<bad.size();i+=1){
        var store=new PbtMemoryStore();var value=pbtSnapshot(1,1795042260l);
        var scene=new NativeTrustedPacket(value).presentation;var row=scene.cacheRow();row["pointText"]=bad[i];
        var owner=new NativeUpcomingCache(store,base,value[1]["instance"]);
        store.write(owner.key,{"instance"=>value[1]["instance"],"rows"=>[row]});
        var refused=false;var result=null;try{result=owner.load();}catch(e){refused=true;}
        Test.assertMessage(!refused&&result.size()==1&&result[0].point==null&&result[0].displayTarget==1795042260l,"invalid optional queue point becomes unavailable while facts survive mutation="+i);
        owner.save([scene]);result=owner.load();
        Test.assert(result.size()==1&&result[0].point!=null&&result[0].displayTarget==1795042260l);
    }
    logger.debug("STORED_UPCOMING_POINTS cases="+bad.size()+" recovery=true");return true;
}
