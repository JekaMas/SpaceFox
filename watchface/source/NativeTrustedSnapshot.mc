import Toybox.Lang;

// One ordering rule for accepted RAM and persisted publisher snapshots.
// A later source-validation epoch wins; within one epoch the same publisher
// instance must advance its generation. Cross-instance ties are not ordered.
(:background, :extendedCode, :typecheck(false))
function nativePublisherNewer(a,b,allowEqual) {
    if(!(a instanceof Dictionary)||!(b instanceof Dictionary)){return false;}
    var at=a["selectionValidatedUtc"];var bt=b["selectionValidatedUtc"];
    var ag=a["generation"];var bg=b["generation"];
    if((at!=null&&!(at instanceof Number||at instanceof Long))||
       (bt!=null&&!(bt instanceof Number||bt instanceof Long))||
       !(ag instanceof Number||ag instanceof Long)||!(bg instanceof Number||bg instanceof Long)||
       !(a["instance"] instanceof String)||!(b["instance"] instanceof String)){return false;}
    // A source epoch may legitimately be absent before the first validated
    // traversal. A real epoch advances that state; null never replaces one.
    if(at==null&&bt!=null){return false;}if(at!=null&&bt==null){return true;}
    if(at!=null&&bt!=null&&at!=bt){return at>bt;}
    if(!a["instance"].equals(b["instance"])){return false;}
    return allowEqual?ag>=bg:ag>bg;
}

(:background, :extendedCode, :typecheck(false))
function nativeSnapshotNumeric(value,nullable) {
    return value==null?nullable:(value instanceof Number||value instanceof Long||value instanceof Float||value instanceof Double);
}
// Normalize the current SDK/persisted envelope before indexing its cells.
// Optional position data has its separate unavailable-value projection below.
(:background, :extendedCode, :typecheck(false))
function nativeSnapshotEnvelope(value) {
    if(!(value instanceof Array)||value.size()!=7||value[0]!=1||
       !(value[1] instanceof Dictionary)||!(value[2] instanceof Dictionary)||
       !(value[4] instanceof Array)||!(value[5] instanceof Array)||
       !(value[6]==null||value[6] instanceof Dictionary)){return false;}
    var publisher=value[1];var policy=value[2];
    if(!(publisher["instance"] instanceof String)||!nativeSnapshotNumeric(publisher["generation"],false)||
       !nativeSnapshotNumeric(publisher["selectionValidatedUtc"],true)){return false;}
    var required=["normal_interval_seconds","near_interval_seconds","stale_cycles"];
    for(var i=0;i<required.size();i+=1){var cell=policy[required[i]];if(!nativeSnapshotNumeric(cell,false)||cell<1){return false;}}
    var fast=policy["fast_interval_seconds"];return nativeSnapshotNumeric(fast,true)&&(fast==null||fast>=1);
}
(:extendedCode, :typecheck(false))
function nativeSnapshotPoint(value) {
    if(!(value instanceof Array)||value.size()!=2){return null;}
    var longitude=value[0];var latitude=value[1];
    if(!(longitude instanceof String||nativeSnapshotNumeric(longitude,false))||
       !(latitude instanceof String||nativeSnapshotNumeric(latitude,false))){return null;}
    longitude=longitude.toFloat();latitude=latitude.toFloat();
    if(longitude==null||latitude==null||!(longitude>= -180&&longitude<=180&&latitude>= -90&&latitude<=90)){return null;}
    return [longitude,latitude];
}

// The publisher supplies this bounded positional schema over HTTPS. Two slots
// keep the previously selected snapshot intact until the new pointer is saved.
(:background, :extendedCode, :typecheck(false))
class NativeTrustedStore {
    // Save progresses candidate -> slot -> published pointer. A failed write
    // never moves the durable active pointer to a partially written slot.
    const IDLE=0;const CANDIDATE=1;const SLOT_WRITTEN=2;const COMMITTED=3;
    var phase=0;var store;var base;var token=null;
    function initialize(adapter,url){store=adapter==null?new NativeStore():adapter;base=url;}
    function activeKey(){return "sf.snapshot.active:"+base;}
    function slotKey(slot){return "sf.snapshot."+slot+":"+base;}
    function sourceMarker(value){
        return value instanceof Dictionary&&value["base"] instanceof String&&value["base"].equals(base)&&
            value["slot"] instanceof Number&&value["slot"]>=0&&value["slot"]<=1&&
            (value["sequence"] instanceof Number||value["sequence"] instanceof Long)&&value["sequence"]>=1;
    }
    function marker(){return store.read(activeKey());}
    function load(){return loadMarker(marker());}
    function loadMarker(marker){
        if(!sourceMarker(marker)){return null;}
        token=marker["sequence"];var value=store.read(slotKey(marker["slot"]));
        if(!(value instanceof Array)||value.size()!=7||value[0]!=1){return null;}return value;
    }
    function integer(value){if(!nativeSnapshotNumeric(value,true)){throw new Lang.InvalidValueException("Invalid snapshot numeric cell");}return value==null?null:value.toLong();}
    function normalize(value){
        if(!nativeSnapshotEnvelope(value)){throw new Lang.InvalidValueException("Invalid snapshot envelope");}
        var publisher=value[1];publisher["generation"]=integer(publisher["generation"]);publisher["selectionValidatedUtc"]=integer(publisher["selectionValidatedUtc"]);
        var policy=value[2];var names=["normal_interval_seconds","near_interval_seconds","fast_interval_seconds","stale_cycles"];for(var n=0;n<names.size();n+=1){var k=names[n];policy[k]=integer(policy[k]);}
        var rows=[];if(value[3]!=null){rows.add(value[3]);}rows.addAll(value[4]);
        for(var i=0;i<rows.size();i+=1){var row=rows[i];if(!(row instanceof Array)||row.size()!=22){throw new Lang.InvalidValueException("Invalid snapshot row");}var nums=[10,13,14,15,20];for(var j=0;j<nums.size();j+=1){var k=nums[j];row[k]=integer(row[k]);}row[16]=policy;}
        for(var t=0;t<value[5].size();t+=1){var wrapper=value[5][t];if(!(wrapper instanceof Dictionary)||!(wrapper["terminal"] instanceof Dictionary)){throw new Lang.InvalidValueException("Invalid snapshot terminal");}wrapper["source_validated_utc"]=integer(wrapper["source_validated_utc"]);var terminal=wrapper["terminal"];var tn=["source_validated_utc","source_updated_utc","source_updated_subsecond"];for(var z=0;z<tn.size();z+=1){terminal[tn[z]]=integer(terminal[tn[z]]);}}
        var bridge=value[6];if(bridge!=null){if(!nativeSnapshotNumeric(bridge["version"],false)){throw new Lang.InvalidValueException("Invalid snapshot bridge");}bridge["version"]=integer(bridge["version"]).toNumber();var revision=bridge["artRevision"];if(nativeSnapshotNumeric(revision,false)){bridge["artRevision"]=revision.toNumber();}var refs=[bridge["selection"],bridge["transfer"]];for(var r=0;r<refs.size();r+=1){if(refs[r]!=null){if(!(refs[r] instanceof Dictionary)||!nativeSnapshotNumeric(refs[r]["decodedBytes"],false)){throw new Lang.InvalidValueException("Invalid snapshot reference");}refs[r]["decodedBytes"]=refs[r]["decodedBytes"].toNumber();}}}
    }
    function writeCandidate(slot,value){
        if(phase!=CANDIDATE){throw new Lang.InvalidValueException("No snapshot candidate");}
        store.write(slotKey(slot),value);phase=SLOT_WRITTEN;
    }
    function publishCandidate(slot,sequence,publisher){
        if(phase!=SLOT_WRITTEN){throw new Lang.InvalidValueException("Snapshot slot is incomplete");}
        var stamp={"generation"=>publisher["generation"],"instance"=>publisher["instance"],"selectionValidatedUtc"=>publisher["selectionValidatedUtc"]};
        store.write(activeKey(),{"base"=>base,"slot"=>slot,"sequence"=>sequence,"publisher"=>stamp});token=sequence;phase=COMMITTED;
    }
    function save(value){
        if(!(value instanceof Array)||value.size()!=7||value[0]!=1){return false;}
        normalize(value);return saveNormalized(value);
    }
    function saveNormalized(value){
        var observed=marker();var prior=observed;if(!sourceMarker(prior)){prior=null;}
        // A delayed response or stale CDN object must not publish an older
        // generation over the last complete slot, including after restart.
        var current=null;var stamp=prior instanceof Dictionary?prior["publisher"]:null;
        // A malformed summary cannot permanently veto valid newer data.
        // Recover the ordering floor from the complete current-format slot.
        if(!nativePublisherNewer(stamp,stamp,true)&&prior!=null){
            current=loadMarker(prior);stamp=current==null?null:current[1];
            if(!nativePublisherNewer(stamp,stamp,true)){stamp=null;current=null;}
        }
        if(stamp!=null&&!nativePublisherNewer(value[1],stamp,false)){
            if(!nativePublisherNewer(value[1],stamp,true)){return false;}
            // A tied immutable revision is successful only when all normalized
            // facts match. It never moves the pointer or restamps source age.
            if(current==null){current=loadMarker(prior);}
            if(current==null){return false;}normalize(current);return nativeSame(value,current);
        }
        current=null;
        phase=CANDIDATE;
        var slot=0;var sequence=1;
        if(observed instanceof Dictionary&&(observed["sequence"] instanceof Number||observed["sequence"] instanceof Long)&&observed["sequence"]>=1){sequence=observed["sequence"]+1;}
        if(prior instanceof Dictionary&&prior["base"] instanceof String&&prior["base"].equals(base)&&prior["slot"]==0){slot=1;}
        writeCandidate(slot,value);publishCandidate(slot,sequence,value[1]);
        // Keep only future-ordering facts needed by the request policy.
        var targets=[];var rows=[];if(value[3]!=null){rows.add(value[3]);}rows.addAll(value[4]);
        for(var i=0;i<rows.size();i+=1){var target=rows[i][14];if(target!=null&&targets.indexOf(target)<0){targets.add(target);}}
        try{store.write("sf.transfer.plan:"+base,{"base"=>base,"sequence"=>sequence,"targets"=>targets});}catch(ignore){}return true;
    }
}

// SceneContext and the existing renderer remain the presentation owners.
(:extendedCode, :typecheck(false))
class NativeTrustedPacket extends NativeFeed {
    function ref(r,prefix){shape(r,["path","sha256","decodedBytes"],[]);if(!hex(r["sha256"])||!integer(r["decodedBytes"])||r["decodedBytes"]<1||r["decodedBytes"]>4096||!same(r["path"],prefix+"/"+r["sha256"]+(prefix.equals("rasters")?".sfr":".json"))){fail();}return r;}
    function scene(row,policy){
        if(row==null){return null;}if(!(row instanceof Array)||row.size()!=22){throw new Lang.InvalidValueException("Invalid snapshot row");}
        var keys=["id","rocket","operator","operatorShort","purpose","site","modelId","operatorId","siteId","point","target","precision","date","retentionDeadline","orderingUtc","sourceValidated","freshnessPolicy","rescheduled","stale","sourceHold","displayTarget","reminderEligible"];
        var d={};for(var i=0;i<keys.size();i+=1){d[keys[i]]=row[i];}
        var point=row[9];d["point"]=nativeSnapshotPoint(point);d["pointText"]=d["point"]==null?null:point;
        d["freshnessPolicy"]=policy;return new SceneContext(d);
    }
    function initialize(value){
        if(!nativeSnapshotEnvelope(value)){throw new Lang.InvalidValueException("Invalid snapshot");}
        var policy=value[2];presentation=scene(value[3],policy);upcomingScenes=[];
        for(var i=0;i<value[4].size();i+=1){upcomingScenes.add(scene(value[4][i],policy));}
        // Wire rows retain their terminal wrapper. The foreground queue owner
        // consumes the terminal facts themselves, projected once at admission.
        terminalUpdates=[];
        for(var t=0;t<value[5].size();t+=1){
            if(!(value[5][t] instanceof Dictionary)||!(value[5][t]["terminal"] instanceof Dictionary)){throw new Lang.InvalidValueException("Invalid snapshot terminal");}
            terminalUpdates.add(value[5][t]["terminal"]);
        }
        bridge=value[6];document={"publisher"=>value[1],"refreshPolicy"=>policy,"launch"=>presentation==null?null:{"launch_id"=>presentation.launchId}};
        validation=presentation==null?null:presentation.sourceValidated;stale=presentation==null?false:presentation.stale;rescheduled=presentation==null?false:presentation.rescheduled;
    }
    function refreshTarget(){return presentation==null?null:presentation.retentionTarget;}
    function advance(now){if(presentation!=null){presentation.advanceFreshness(now);stale=presentation.stale;}}
    function compact(){}
}
