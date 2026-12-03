import Toybox.Graphics;
import Toybox.Lang;
import Toybox.StringUtil;
import Toybox.Cryptography;
import Toybox.System;

(:extendedCode, :typecheck(false)) function sfrCompactDigest(text){return StringUtil.convertEncodedString(text,{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_HEX,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY});}
(:extendedCode, :typecheck(false)) function sfrDigestText(bytes){return StringUtil.convertEncodedString(bytes,{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_HEX}).toLower();}

// One bounded chunk and one previous scanline. No complete pixel array, geometry
// AST, network, storage or decoder work is owned by redraw.
// Hot pixel loops remain resident; only cold construction/chunk admission is
// paged. NativeCacheCore paging funds this within the same foreground cap.
(:typecheck(false))
class NativeSfrDecoder {
    var skipOutline=false;var verifyOnly=false;var immutable;var descriptor;var bitmap;var dc;var hash;var row=[]b;var colors=[];var width;var height;var channels;var rgbRowBitmap=null;var rgbRowDc=null;var outlineBitmap=null;var outlineDc=null;var y=0;var shard=0;var data=null;var payloadStart=0;var dataSize=0;var block=null;var blockStart=-1;var offset=0;var chunkStart=0;var endRow=0;var done=false;var leftR=0;var leftG=0;var leftB=0;
    (:extendedCode)
    function initialize(adapter,d){
        skipOutline=d.hasKey("__localBundledOutline")&&d["__localBundledOutline"]==true;d.remove("__localBundledOutline");verifyOnly=d.hasKey("__verifyOnly")&&d["__verifyOnly"]==true;d.remove("__verifyOnly");immutable=new NativeImmutable(adapter);descriptor=d;width=d["canvas"][0];height=d["canvas"][1];channels=d["channels"];hash=new Cryptography.Hash({:algorithm=>Cryptography.HASH_SHA256});
        if(verifyOnly&&channels!=4){fail();}
        if(!verifyOnly){bitmap=createBitmap({:width=>width,:height=>height,:alphaBlending=>Graphics.ALPHA_BLENDING_FULL});if(bitmap==null){fail();}dc=bitmap.getDc();dc.setColor(Graphics.COLOR_TRANSPARENT,Graphics.COLOR_TRANSPARENT);dc.clear();if(channels==3){rgbRowBitmap=createBitmap({:width=>width,:height=>1,:alphaBlending=>Graphics.ALPHA_BLENDING_FULL});if(rgbRowBitmap==null){fail();}rgbRowDc=rgbRowBitmap.getDc();if(!skipOutline){outlineBitmap=createBitmap({:width=>390,:height=>390,:palette=>[Graphics.COLOR_BLACK,0xBEE1F0],:colorDepth=>1});if(outlineBitmap==null){fail();}outlineDc=outlineBitmap.getDc();outlineDc.setColor(Graphics.COLOR_BLACK,Graphics.COLOR_BLACK);outlineDc.clear();outlineDc.setColor(0xBEE1F0,Graphics.COLOR_TRANSPARENT);}}}
    }
    (:extendedCode) function createBitmap(options){return Graphics.createBufferedBitmap(options).get();}
    (:extendedCode) function dispose(){dc=null;rgbRowDc=null;outlineDc=null;bitmap=null;rgbRowBitmap=null;outlineBitmap=null;data=null;block=null;descriptor=null;immutable=null;hash=null;row=[]b;colors=[];}
    (:extendedCode)
    function fail(){throw new Lang.InvalidValueException("Invalid SFR1 raster");}
    (:extendedCode)
    function chunk(){
        if(shard>=descriptor["shards"].size()){fail();}
        var item=descriptor["shards"][shard];
        if(!(item instanceof Array)||item.size()!=3||item[0]!=1||!(item[1] instanceof ByteArray)||!(item[2] instanceof Number||item[2] instanceof Long)){fail();}
        var raw=immutable.raw({"sha256"=>sfrDigestText(item[1]),"decodedBytes"=>item[2]});
        if(!(raw instanceof String)||raw.length()<8||!raw.substring(0,5).equals("SFR1:")){fail();}

        // Inspect only the bounded ASCII header. Copying two almost-complete
        // tails retains three4KiB strings and can exhaust the ordinary heap.
        var tail=raw.substring(5,raw.length()<16?raw.length():16);
        var a=tail.find(":");if(a==null){fail();}
        var start=tail.substring(0,a);
        var rest=tail.substring(a+1,tail.length());
        var b=rest.find(":");if(b==null){fail();}
        var count=rest.substring(0,b);
        var startOffset=5+a+b+2;var encodedLength=raw.length()-startOffset;
        tail=null;rest=null;
        if(!start.equals(y.toString())||count.length()<1||count.length()>3||count.substring(0,1).equals("0")){fail();}
        for(var i=0;i<count.length();i+=1){if("0123456789".find(count.substring(i,i+1))==null){fail();}}
        var rows=count.toNumber();if(rows==null||rows<1||y+rows>height){fail();}
        if(encodedLength<=0||encodedLength%4!=0){fail();}var padding=0;
        if(raw.substring(raw.length()-1,raw.length()).equals("=")){padding+=1;if(raw.substring(raw.length()-2,raw.length()-1).equals("=")){padding+=1;}}
        dataSize=encodedLength/4*3-padding;if(dataSize<1||dataSize>3072){fail();}
        // Keep the original verified shard and decode one 128-character block
        // on demand. A full payload substring can exceed the remaining normal
        // watch-face heap even when its 4 KiB input is already resident.
        data=raw;payloadStart=startOffset;block=null;blockStart=-1;offset=0;chunkStart=y;endRow=y+rows;if(row.size()==0){for(var j=0;j<width*channels;j+=1){row.add(0);}}else if(channels!=3){for(var j=0;j<row.size();j+=1){row[j]=0;}}if(channels==3){rgbRowDc.setColor(Graphics.COLOR_BLACK,Graphics.COLOR_BLACK);rgbRowDc.clear();}else if(!verifyOnly){if(colors.size()==0){for(var pixel=0;pixel<width;pixel+=1){colors.add(Graphics.COLOR_TRANSPARENT);}}else{for(var pixel=0;pixel<colors.size();pixel+=1){colors[pixel]=Graphics.COLOR_TRANSPARENT;}}}shard+=1;
    }
    function byteAt(at){
        if(data==null||at<0||at>=dataSize){fail();}var first=at/96*96;
        if(block==null||blockStart!=first){var begin=payloadStart+first/96*128;var end=begin+128;if(end>data.length()){end=data.length();}var encoded=data.substring(begin,end);if(!(encoded instanceof String)){fail();}var bytes=StringUtil.convertEncodedString(encoded,{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_BASE64,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY});var canonical=StringUtil.convertEncodedString(bytes,{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_BASE64});if(!canonical.equals(encoded)||bytes.size()!=((dataSize-first)<96?dataSize-first:96)){fail();}block=bytes;blockStart=first;}
        return block[at-blockStart];
    }
    function span(x,length,value){if(!verifyOnly&&value!=Graphics.COLOR_TRANSPARENT){if(channels==3){rgbRowDc.setColor(value,Graphics.COLOR_TRANSPARENT);rgbRowDc.fillRectangle(x,0,length,1);}else{dc.setColor(value,Graphics.COLOR_TRANSPARENT);dc.fillRectangle(x,y,length,1);}}}
    function paintCopy(x,length){
        if(verifyOnly){return;}var first=x;var current=colors[x];for(var n=1;n<length;n+=1){var next=colors[x+n];if(next!=current){span(first,x+n-first,current);first=x+n;current=next;}}span(first,x+length-first,current);
    }
    (:extendedCode) function channelDistance(a,b){var d=a-b;return d<0?-d:d;}
    // Compare neighbouring source pixels at its unchanged ACTIVE coordinate.
    // The one-bit buffer stays the same 390px projection and uses two colors.
    (:extendedCode) function outlinePixel(x,r,g,b){
        var at=x*3;if(x==0){leftR=r;leftG=g;leftB=b;}var change=channelDistance(r,leftR);var n=channelDistance(g,leftG);if(n>change){change=n;}n=channelDistance(b,leftB);if(n>change){change=n;}
        if(y>0){n=channelDistance(r,row[at]);if(n>change){change=n;}n=channelDistance(g,row[at+1]);if(n>change){change=n;}n=channelDistance(b,row[at+2]);if(n>change){change=n;}}
        if(!skipOutline && change>8){outlineDc.drawPoint(x,y);}row[at]=r;row[at+1]=g;row[at+2]=b;leftR=r;leftG=g;leftB=b;
    }
    (:extendedCode) function oneRow(){
        if(data==null){chunk();}var x=0;
        while(x<width){if(offset>=dataSize){fail();}var token=byteAt(offset);offset+=1;var count=(token&127)+1;if(x+count>width){fail();}if(token<128){if(offset+channels>dataSize){fail();}var r=byteAt(offset);var g=byteAt(offset+1);var b=byteAt(offset+2);var alpha=channels==3?255:byteAt(offset+3);var value=Graphics.COLOR_TRANSPARENT;if(!verifyOnly){value=alpha==255?r*65536+g*256+b:alpha==0?Graphics.COLOR_TRANSPARENT:Graphics.createColor(alpha,r,g,b);}if(channels==3){if(skipOutline){for(var n=0;n<count;n+=1){var at=(x+n)*3;row[at]=r;row[at+1]=g;row[at+2]=b;}}else{for(var n=0;n<count;n+=1){outlinePixel(x+n,r,g,b);}}}else{for(var n=0;n<count;n+=1){if(!verifyOnly){colors[x+n]=value;}var at=(x+n)*4;row[at]=r;row[at+1]=g;row[at+2]=b;row[at+3]=alpha;}}offset+=channels;span(x,count,value);}else if(channels==4){paintCopy(x,count);}else{if(skipOutline){if(y==chunkStart){for(var n=0;n<count;n+=1){var at=(x+n)*3;row[at]=0;row[at+1]=0;row[at+2]=0;}}}else{for(var n=0;n<count;n+=1){var at=(x+n)*3;var r=y==chunkStart?0:row[at];var g=y==chunkStart?0:row[at+1];var b=y==chunkStart?0:row[at+2];outlinePixel(x+n,r,g,b);}}}x+=count;}
        if(channels==3){dc.drawBitmap(0,y,rgbRowBitmap);}hash.update(row);y+=1;if(y==endRow){if(offset!=dataSize){fail();}data=null;block=null;}if(y==height){if(shard!=descriptor["shards"].size()||data!=null){fail();}var digest=StringUtil.convertEncodedString(hash.digest(),{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_HEX}).toLower();if(!digest.equals(descriptor["pixelSha256"])){fail();}done=true;row=[]b;colors=[];outlineDc=null;descriptor=null;dc=null;hash=null;rgbRowDc=null;rgbRowBitmap=null;}
    }
    // Bound each callback by elapsed work as well as a fixed maximum number of
    // indivisible rows. The first row is always permitted so a slow row cannot
    // starve progress; shard boundaries still yield before the next read.
    function nowMillis(){return System.getTimer();}
    function step(){if(data==null&&!done){chunk();return false;}var start=nowMillis();var rows=0;while(!done&&rows<16&&(rows==0||nowMillis()-start<(channels==3&&skipOutline?12:18))){oneRow();rows+=1;if(data==null){break;}}return done;}
}

(:typecheck(false))
class NativeSfrRenderer extends NativeVisualRenderer {
    var bundledOutline=false;var siteCountryBitmap=null;var mapBitmap=null;var mapOutline=null;var scene=null;var selectionHash="";
    function initialize(){NativeVisualRenderer.initialize();}

}

(:extendedCode, :typecheck(false))
class NativeSfrBuild {
    var preferBundled=false;var preferBundledRocket=false;var store;var base;var packet;var immutable;var scene;var expected=[];var role=0;var decoder=null;var result;var complete=false;var closureChecked=false;var closureAt=0;var selection;var rootReady=false;var rootParsed=false;var pendingRoot=null;var pendingRead=null;var pendingDescriptor=null;var rasterBytes=0;var rasterObjects=0;var readKind=0;var names;var sceneFields=0;
    function initialize(adapter,url,p){store=adapter;base=url;packet=p;immutable=new NativeImmutable(store);selection=p.bridge["selection"];names=["map","rocket","siteCountry"];result=new NativeSfrRenderer();}
    function dispose(){if(pendingRead!=null){pendingRead.dispose();pendingRead=null;}if(decoder!=null){decoder.dispose();decoder=null;}result=null;scene=null;pendingRoot=null;rootParsed=false;packet=null;immutable=null;pendingDescriptor=null;expected=[];store=null;selection=null;names=null;}
    function fail(){throw new Lang.InvalidValueException("Invalid native SFR1M scene");}
    function same(a,b){return nativeSame(a,b);}
    function useBundledRocket(modelId,revision){
        return modelId instanceof String && NativeModels.hasSpecific(modelId) &&
            (!(revision instanceof Number || revision instanceof Long) || revision<1);
    }
    function ref(r,prefix){packet.ref(r,prefix);return r;}
    function add(r){addTuple(0,sfrCompactDigest(r["sha256"]),r["decodedBytes"]);}
    function sameDigest(a,b){if(a.size()!=32||b.size()!=32){return false;}for(var i=0;i<32;i+=1){if(a[i]!=b[i]){return false;}}return true;}
    function addTuple(kind,digest,bytes){for(var i=0;i<expected.size();i+=1){if(sameDigest(expected[i][1],digest)){if(expected[i][0]!=kind||expected[i][2]!=bytes){fail();}return expected[i];}}var entry=[kind,digest,bytes];expected.add(entry);if(kind==1){rasterBytes+=bytes;rasterObjects+=1;if(rasterBytes>98304||rasterObjects>32){fail();}}return entry;}
    function objectField(path,key,value){
        if(path.equals("/mapSource")){if(key.equals("corresponding")||key.equals("notices")){sourceRef(value);}else if(key.equals("recipeSha256")||key.equals("worldSha256")){if(!packet.hex(value)){fail();}}else{fail();}return null;}
        if(path.find("/roles/")==0&&key.equals("descriptor")){ref(value,"descriptors");return [value["sha256"],value["decodedBytes"]];}
        if(path.equals("/roles")&&value!=null){packet.shape(value,["entityId","descriptor"],[]);var index=key.equals("map")?3:key.equals("rocket")?1:4;var identity=packet.bridge["ids"][index];if(identity==null||!packet.same(value["entityId"],identity)){fail();}return value["descriptor"];}
        if((path.equals("/origins/model")||path.equals("/origins/operator"))&&key.equals("sourceRecord")){if(value!=null){sourceRef(value);}return value==null?null:true;}
        if(path.equals("")&&key.equals("siteCountrySource")){sourceRef(value);return true;}
        if(path.equals("")&&key.equals("motionSource")){sourceRef(value);return true;}
        if(path.equals("")&&key.equals("sourceDescriptor")){ref(value,"descriptors");return null;}
        if(path.equals("")&&key.equals("scene")&&value!=null){ref(value,"descriptors");return [value["sha256"],value["decodedBytes"]];}
        return value;
    }
    function arrayElement(path,index,value,depth){
        if(readKind==0&&!path.equals("/marker/anchor")&&!path.equals("/marker/colors")){fail();}
        if(readKind==1&&!path.equals("/canvas")&&!path.equals("/sourceCanvas")&&!path.equals("/animation")&&!path.equals("/shards")){fail();}
        if(readKind==2&&!path.equals("/objects")){fail();}
        if(path.equals("/shards")&&depth==1){if(index>=32){fail();}ref(value,"rasters");var compact=sfrCompactDigest(value["sha256"]);if(compact.size()!=32){fail();}return addTuple(1,compact,value["decodedBytes"]);}
        if(path.equals("/shards")&&depth>1){fail();}
        if(path.equals("/objects")&&depth==1){if(index>=40||index>=expected.size()||!(value instanceof Array)||value.size()!=3||!packet.integer(value[0])||(value[0]!=0&&value[0]!=1)||!packet.hex(value[1])||!packet.integer(value[2])||value[2]<1||value[2]>4096||value[0]!=expected[index][0]||value[2]!=expected[index][2]||!sameDigest(sfrCompactDigest(value[1]),expected[index][1])){fail();}return null;}
        if(path.equals("/objects")&&(depth>2||depth==2&&index>=3)){fail();}
        if(path.equals("/animation")&&(depth>3||depth==1&&index>=2||depth==2&&index>=16||depth==3&&index>=4)){fail();}
        if(((path.equals("/canvas")||path.equals("/sourceCanvas"))&&index>=2)||(path.equals("/marker/anchor")&&index>=2)||(path.equals("/marker/colors")&&index>=3)){fail();}
        return value;
    }
    function knownField(path,key){
        var allowed=null;
        if(path.equals("")){allowed=readKind==0?["type","schemaVersion","rendererProfile","layoutRevision","sourceSelection","launchId","modelId","operatorId","siteId","countryId","sourcePosition","position","positionMode","mapDefinitionSha256","mapSource","marker","roles"]:readKind==1?["type","schemaVersion","rendererProfile","canvas","channels","pixelSha256","sourceDescriptor","sourceSemanticSha256","animation","shards"]:["type","schemaVersion","rendererProfile","scene","objects"];}
        else if(path.equals("/roles")){allowed=names;}
        else if(path.equals("/origins")){allowed=["model","operator"];}
        else if(path.equals("/origins/model")||path.equals("/origins/operator")){allowed=["ownerId","countryId","sourceRecord"];}
        else if(path.equals("/mapSource")){allowed=["recipeSha256","worldSha256","corresponding","notices"];}
        else if(path.equals("/marker")){allowed=["anchor","diameter","colors"];}
        else if(path.equals("/position")||path.equals("/sourcePosition")){allowed=["encoding","latitude","longitude","units","qualification"];}
        else if(path.equals("/roles/map")||path.equals("/roles/rocket")||path.equals("/roles/siteCountry")){allowed=["entityId","descriptor"];}
        else{allowed=["path","sha256","decodedBytes"];}
        if(path.equals("")){if(readKind==0){allowed=sceneKeys();}else if(readKind==1){allowed=allowed.slice(0,allowed.size());allowed.add("sourceCanvas");allowed.add("motionSource");}}
        var at=allowed.indexOf(key);if(at<0){fail();}if(path.equals("")&&readKind==0){sceneFields=sceneFields|(1<<at);}
    }
    function sourceRef(r){packet.shape(r,["path","sha256","decodedBytes"],[]);if(!packet.hex(r["sha256"])||!packet.integer(r["decodedBytes"])||r["decodedBytes"]<1||r["decodedBytes"]>1048576||!packet.same(r["path"],"sources/"+r["sha256"]+".json")){fail();}}
    function sceneField(key,value){
        if(key.equals("type")&&!packet.same(value,"native-scene")||key.equals("schemaVersion")&&(!packet.integer(value)||value!=3)||key.equals("rendererProfile")&&!packet.same(value,"SFR1M")||key.equals("layoutRevision")&&!packet.same(value,"native-04-motion-v1")){fail();}
        var identity=["launchId","modelId","operatorId","siteId","countryId"].indexOf(key);if(identity>=0&&!same(value,packet.bridge["ids"][identity])){fail();}
        if(key.equals("positionMode")){var site=packet.bridge["site"];if(!same(value,site==null?null:site["positionMode"])){fail();}}
        if(key.equals("origins")){admitOrigins(value);return null;}
        if(key.equals("siteCountrySource")&&value!=true){fail();}
        if(key.equals("sourcePosition")||key.equals("position")){var site=packet.bridge["site"];if(!same(value,site==null?null:site[key])){fail();}return key.equals("position")&&value!=null?true:null;}
        if(key.equals("sourceSelection")){ref(value,"descriptors");return null;}
        if(key.equals("mapDefinitionSha256")){if(value!=null&&!packet.hex(value)){fail();}return value==null?null:true;}
        if(key.equals("marker")){if(value!=null&&!same(value,{"anchor"=>[335,165],"diameter"=>28,"colors"=>[0,0xf7f9fc,0xffd166]})){fail();}return value==null?null:true;}
        if(key.equals("mapSource")){if(value!=null){packet.shape(value,["recipeSha256","worldSha256","corresponding","notices"],[]);}return value==null?null:true;}
        return value;
    }
    function keepSceneField(key){return key.equals("position")||key.equals("roles")||key.equals("mapDefinitionSha256")||key.equals("marker")||key.equals("mapSource");}
    function sceneKeys(){var keys=["type","schemaVersion","rendererProfile","layoutRevision","sourceSelection","launchId","modelId","operatorId","siteId","countryId","sourcePosition","position","positionMode","mapDefinitionSha256","mapSource","marker","roles"];keys.add("origins");keys.add("siteCountrySource");return keys;}
    function admitOrigins(origins){
        packet.shape(origins,["model","operator"],[]);var modes=["model","operator"];for(var i=0;i<2;i+=1){var origin=origins[modes[i]];packet.shape(origin,["ownerId","countryId","sourceRecord"],[]);var owner=packet.bridge["ids"][i==0?1:2];if(!same(origin["ownerId"],owner)||!packet.id(origin["countryId"],"country",true)||owner==null&&origin["countryId"]!=null||origin["sourceRecord"]!=true){fail();}}
    }
    function beginStep(){
        if(rootReady){return true;}
        // Parsing an already loaded root and validating its resulting scene
        // are separate callbacks: the latter retains the full read reserve.
        if(rootParsed){scene=pendingRoot;pendingRoot=null;rootParsed=false;finishBegin();rootReady=true;return true;}
        if(pendingRead==null){if(packet.bridge==null||packet.bridge["version"]!=3||selection==null){fail();}ref(selection,"descriptors");readKind=0;pendingRead=new NativeSfrReadJob(self,selection,true);return false;}
        if(!pendingRead.step()){return false;}pendingRoot=pendingRead.result;pendingRead=null;rootParsed=true;return false;
    }
    function finishBegin(){
        if(sceneFields!=(1<<sceneKeys().size())-1){fail();}packet.shape(scene,["position","roles","mapDefinitionSha256","marker","mapSource"],[]);
        if(scene["position"]!=null){if(scene["mapDefinitionSha256"]!=true||scene["marker"]!=true||scene["mapSource"]!=true){fail();}}
        packet.shape(scene["roles"],names,[]);if(scene["position"]==null&&(scene["roles"]["map"]!=null||scene["marker"]!=null)){fail();}add(selection);
        // Provenance is digest-bound by the raw root. Only current scene facts
        // and selected role references need to remain resident after admission.
        scene.remove("mapSource");scene.remove("mapDefinitionSha256");scene.remove("marker");result.scene=scene;result.selectionHash=selection["sha256"];
        var modelId=packet.bridge["ids"][1];var revision=packet.bridge["artRevision"];
        // The producer's artwork epoch changes when corrected model art is
        // published. Earlier snapshots retain their map and verified objects,
        // but cannot replace a known model's newer bundled rocket image.
        preferBundledRocket=useBundledRocket(modelId,revision);
    }
    function roleRef(name){
        var tuple=scene["roles"][name];if(tuple==null){return null;}var r={"sha256"=>tuple[0],"decodedBytes"=>tuple[1]};add(r);scene["roles"][name]=null;readKind=1;return r;
    }
    function finishRole(name,d){
        var moving=name.equals("rocket");packet.shape(d,["type","schemaVersion","rendererProfile","canvas","channels","pixelSha256","sourceDescriptor","sourceSemanticSha256","animation","shards"],moving?["sourceCanvas","motionSource"]:[]);if(moving&&(!d.hasKey("sourceCanvas")||!d.hasKey("motionSource"))){fail();}
        var size=name.equals("map")?[390,390]:name.equals("rocket")?[54,124]:[20,12];
        if(!packet.same(d["type"],"raster")||!packet.integer(d["schemaVersion"])||d["schemaVersion"]!=(moving?2:1)||!packet.same(d["rendererProfile"],moving?"SFR1M":"SFR1")||!same(d["canvas"],size)||!packet.integer(d["channels"])||d["channels"]!=(name.equals("map")?3:4)||!packet.hex(d["pixelSha256"])||!name.equals("map")&&!packet.hex(d["sourceSemanticSha256"])||name.equals("map")&&d["sourceSemanticSha256"]!=null||!(d["shards"] instanceof Array)||d["shards"].size()<1||d["shards"].size()>32){fail();}
        if(!moving&&!same(d["animation"],[0,[]])){fail();}if(moving){var canvas=d["sourceCanvas"];if(!(canvas instanceof Array)||canvas.size()!=2||!packet.integer(canvas[0])||!packet.integer(canvas[1])||canvas[0]<1||canvas[0]>256||canvas[1]<1||canvas[1]>256||d["motionSource"]!=true){fail();}}
        new NativeAnimation().validate(d["animation"]);
        d.remove("sourceDescriptor");d.remove("sourceSemanticSha256");d.remove("animation");d.remove("sourceCanvas");d.remove("motionSource");return d;
    }
    function checkIndex(index){
        packet.shape(index,["type","schemaVersion","rendererProfile","scene","objects"],[]);if(!packet.same(index["type"],"native-transfer")||!packet.integer(index["schemaVersion"])||index["schemaVersion"]!=1||!packet.same(index["rendererProfile"],"SFR1M")||!same(index["scene"],[selection["sha256"],selection["decodedBytes"]])||!(index["objects"] instanceof Array)||index["objects"].size()!=expected.size()||expected.size()>40){fail();}var total=0;for(var i=0;i<expected.size();i+=1){total+=expected[i][2];}if(total>114688){fail();}
    }
    function checkRaw(r){if(immutable.raw({"sha256"=>sfrDigestText(r[1]),"decodedBytes"=>r[2]})==null){fail();}}
    function closure(){
        // Commit only the complete decoded/pixel-verified current selection.
        var prior=store.read("sf.raster.active");var samePrior=prior instanceof Dictionary&&prior["base"] instanceof String&&prior["base"].equals(base)&&prior["selectionHash"] instanceof String&&prior["selectionHash"].equals(selection["sha256"]);prior=null;
        if(!samePrior){for(var i=0;i<expected.size();i+=1){expected[i][1]=sfrDigestText(expected[i][1]);}expected.add([0,packet.bridge["transfer"]["sha256"],packet.bridge["transfer"]["decodedBytes"]]);store.write("sf.raster.active",{"base"=>base,"catalogDigest"=>packet.bridge["catalogDigest"],"selectionHash"=>selection["sha256"],"refs"=>expected});}result.scene=displayScene();complete=true;packet=null;
    }
    function createDecoder(descriptor){return new NativeSfrDecoder(store,descriptor);}
    function displayScene(){return {"position"=>scene["position"]};}
    function step(){
        if(!rootReady){beginStep();return false;}
        if(role>=names.size()){if(!closureChecked){if(pendingRead==null){readKind=2;pendingRead=new NativeSfrReadJob(self,ref(packet.bridge["transfer"],"descriptors"),false);return false;}if(!pendingRead.step()){return false;}var index=pendingRead.result;pendingRead=null;checkIndex(index);closureChecked=true;scene=displayScene();result.scene=scene;return false;}if(closureAt<expected.size()){var start=System.getTimer();var checked=0;while(closureAt<expected.size()&&checked<4&&(checked==0||System.getTimer()-start<18)){checkRaw(expected[closureAt]);closureAt+=1;checked+=1;}return false;}closure();return true;}
        var name=names[role];if(decoder==null){if(pendingDescriptor!=null){var d=finishRole(name,pendingDescriptor);pendingDescriptor=null;if(name.equals("map")&&preferBundled){d["__localBundledOutline"]=true;result.bundledOutline=true;}if(name.equals("rocket")&&preferBundledRocket){d["__verifyOnly"]=true;}decoder=createDecoder(d);return false;}if(pendingRead==null){var r=roleRef(name);if(r==null){role+=1;return false;}pendingRead=new NativeSfrReadJob(self,r,false);return false;}if(!pendingRead.step()){return false;}pendingDescriptor=pendingRead.result;pendingRead=null;return false;}
        if(decoder.step()){if(name.equals("map")){result.mapBitmap=decoder.bitmap;result.mapOutline=decoder.outlineBitmap;}else if(name.equals("rocket")){if(!preferBundledRocket){result.bitmap=decoder.bitmap;}}else if(name.equals("siteCountry")){result.siteCountryBitmap=decoder.bitmap;}decoder=null;role+=1;}return false;
    }
}

// Read one verified current-format descriptor with bounded hash/parser slices.
(:extendedCode, :typecheck(false)) class NativeSfrReadJob {
    var owner;var ref;var root;var raw;var hashJob;var parser=null;var phase=0;var result=null;
    function initialize(build,reference,isRoot){owner=build;ref=reference;root=isRoot;raw=owner.store.read("sf.obj."+ref["sha256"]);if(!(raw instanceof String)||raw.length()>4096){owner.fail();}hashJob=new NativeDescriptorHashJob(raw);}
    function dispose(){if(parser!=null){parser.dispose();parser=null;}owner=null;raw=null;hashJob=null;ref=null;result=null;phase=-1;}
    function step(){if(phase==0){if(!hashJob.step()){return false;}if(hashJob.byteCount>4096||ref["decodedBytes"]!=null&&hashJob.byteCount!=ref["decodedBytes"]||!hashJob.result.equals(ref["sha256"])){owner.fail();}hashJob=null;parser=new NativeIncrementalJson();parser.feedMode=true;parser.commonKeys=["decodedBytes","path","sha256"];parser.nodeOwner=owner;if(root){parser.rootOwner=owner;}parser.begin(raw,4096);phase=1;return false;}if(!parser.step()){return false;}result=parser.result;parser.dispose();raw=null;parser=null;owner=null;return true;}
}
