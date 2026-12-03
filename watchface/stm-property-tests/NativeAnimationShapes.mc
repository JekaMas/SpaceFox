import Toybox.Lang;
import Toybox.Test;
import Toybox.WatchUi;

// The current rocket descriptor admission calls NativeAnimation.validate.
// Independent fixtures vary one grammar obligation and then recover through
// the same production admission method with a fresh valid descriptor.
(:test,:typecheck(false)) function animationRole(animation) {
    var digest="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    return {"type"=>"raster","schemaVersion"=>2,"rendererProfile"=>"SFR1M",
        "canvas"=>[54,124],"channels"=>4,"pixelSha256"=>digest,
        "sourceDescriptor"=>null,"sourceSemanticSha256"=>digest,
        "animation"=>animation,"shards"=>[[124,sfrCompactDigest(digest),34]],
        "sourceCanvas"=>[54,124],"motionSource"=>true};
}
(:test,:typecheck(false)) function animationDescriptorShapesRecover(logger) {
    var valid=[2000,[[0,0,0,256],[2000,0,0,256]]];
    var invalid=[null,true,[],[0,[[0,0,0,256]]],[1999,[[0,0,0,256],[1999,0,0,256]]],
        [3001,[[0,0,0,256],[3001,0,0,256]]],[2000,null],[2000,[[0,0,0,256]]],
        [2000,[7,[2000,0,0,256]]],[2000,[[0,0,0],[2000,0,0,256]]],
        [2000,[[1,0,0,256],[2000,0,0,256]]],[2000,[[0,1,0,256],[2000,0,0,256]]],
        [2000,[[0,0,0,255],[2000,0,0,256]]],[2000,[[0,0,0,256],[1999,0,0,256]]],
        [2000,[[0,0,0,256],[0,0,0,256],[2000,0,0,256]]],
        [2000,[[0,0,0,256],[2000,-2049,0,256]]],
        [2000,[[0,0,0,256],[2000,2049,0,256]]],
        [2000,[[0,0,0,256],[2000,0,-2049,256]]],
        [2000,[[0,0,0,256],[2000,0,2049,256]]],
        [2000,[[0,0,0,256],[2000,0,0,127]]],
        [2000,[[0,0,0,256],[2000,0,0,513]]],
        [2000,[[0,0,0,256],[2000,true,0,256]]]];
    var tooMany=[];for(var i=0;i<17;i+=1){tooMany.add([i*125,0,0,256]);}
    invalid.add([2000,tooMany]);
    var packet=new NativeTrustedPacket(WatchUi.loadResource(Rez.JsonData.NativeResourceFixture)["payload"]);
    var build=new NativeSfrBuild(new PbtMemoryStore(),"https://animation-shapes.test",packet);
    for(var at=0;at<invalid.size();at+=1){
        var refused=false;
        try{build.finishRole("rocket",animationRole(invalid[at]));}catch(e){refused=true;}
        Test.assertMessage(refused,"invalid rocket animation must refuse mutation="+at);
        var recovered=build.finishRole("rocket",animationRole(valid));
        Test.assert(!recovered.hasKey("animation")&&recovered["canvas"][0]==54&&recovered["channels"]==4);
        Test.assert(!build.complete&&build.decoder==null);
    }
    var edge=[3000,[[0,0,0,256],[1500,-2048,2048,128],[3000,2048,-2048,512]]];
    Test.assert(build.finishRole("rocket",animationRole(edge))["channels"]==4);
    Test.assert(build.finishRole("rocket",animationRole([0,[]]))["channels"]==4);
    build.dispose();Test.assert(build.packet==null&&build.result==null&&build.immutable==null);
    logger.debug("ANIMATION_DESCRIPTOR_SHAPES refused="+invalid.size()+" valid_boundaries=3 recovery=true production_finishRole=true");return true;
}
