import Toybox.StringUtil;
import Toybox.Lang;

// Raw <=4KiB immutable strings only. No parsed scene, native object or bitmap is
// written by background. Active/recovery/feed pins protect referenced content.
(:background, :extendedCode, :typecheck(false))
class NativeImmutable {
    // One active closure and one selected pending closure each own at most
    // forty objects plus catalog/transfer. Packed rows avoid the former
    // nested-array serialization peak while preserving both closures.
    const MAX_ENTRIES=84;const MAX_OBJECT_BYTES=245760;const INDEX_ROW_CHARS=68;const INDEX_ROW_BYTES=34;
    var store;
    function initialize(adapter){store=adapter;}
    function raw(ref){try{return readRaw(ref);}catch(e){return null;}}
    function readRaw(ref){
        var value=store.read("sf.obj."+ref["sha256"]);if(!(value instanceof String)||value.length()>4096){return null;}var h=new NativeWireHash();h.put(value);var digest=h.digest();if(h.count>4096||ref["decodedBytes"]!=null&&h.count!=ref["decodedBytes"]||!digest.equals(ref["sha256"])){return null;}return value;
    }
    function protectedHashes(){
        var pins={};var head=store.read("sf.batch.head");
        var roots=[store.read("sf.raster.active"),head];
        var pending=store.read("sf.batch.refs");
        if(head instanceof Dictionary&&pending instanceof Dictionary&&
            nativeSame(head["base"],pending["base"])&&nativeSame(head["catalogDigest"],pending["catalogDigest"])&&
            head["transfer"] instanceof Dictionary&&nativeSame(head["transfer"]["sha256"],pending["transferDigest"])){roots.add(pending);}
        for(var i=0;i<roots.size();i+=1){var value=roots[i];if(!(value instanceof Dictionary)){continue;}
            if(value["catalogDigest"] instanceof String){pins[value["catalogDigest"]]=true;}
            if(value["transfer"] instanceof Dictionary&&value["transfer"]["sha256"] instanceof String){pins[value["transfer"]["sha256"]]=true;}
            if(value["refs"] instanceof Array){for(var j=0;j<value["refs"].size();j+=1){var ref=value["refs"][j];
                if(ref instanceof Dictionary&&ref["sha256"] instanceof String){pins[ref["sha256"]]=true;}
                else if(ref instanceof Array&&ref.size()==3&&ref[1] instanceof String){pins[ref[1]]=true;}
            }}
        }return pins;
    }
    function indexRecord(digest,byteCount){
        var record=StringUtil.convertEncodedString(digest,{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_HEX,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY});
        record.add((byteCount >> 8)&255);record.add(byteCount&255);return record;
    }
    function indexRows(){
        var saved=store.read("sf.objects");if(saved==null){return []b;}
        if(saved instanceof ByteArray){return saved.size()%INDEX_ROW_BYTES==0&&saved.size()<=96*INDEX_ROW_BYTES?saved:null;}
        var result=[]b;
        if(saved instanceof String){
            if(saved.length()%INDEX_ROW_CHARS!=0||saved.length()>96*INDEX_ROW_CHARS){return null;}
            for(var offset=0;offset<saved.length();offset+=INDEX_ROW_CHARS){
                var row=saved.substring(offset,offset+INDEX_ROW_CHARS);var digest=row.substring(0,64);var size=indexSize(row);
                if(!nativeHex(digest)||size==null){return null;}
                result.addAll(indexRecord(digest,size));
            }
            return result;
        }
        if(!(saved instanceof Array)||saved.size()>96){return null;}
        for(var i=0;i<saved.size();i+=1){
            var row=saved[i];
            if(!(row instanceof Array)||row.size()!=2||!nativeHex(row[0])||!(row[1] instanceof Number||row[1] instanceof Long)||row[1]<1||row[1]>4096){return null;}
            result.addAll(indexRecord(row[0],row[1]));
        }
        return result;
    }
    function binaryIndexSize(index,offset){return index[offset+32]*256+index[offset+33];}
    function binaryIndexDigest(index,offset){
        return StringUtil.convertEncodedString(index.slice(offset,offset+32),{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_HEX}).toLower();
    }
    function indexSize(row){
        var token=row.substring(64,68);for(var i=0;i<4;i+=1){if("0123456789".find(token.substring(i,i+1))==null){return null;}}
        var size=token.toNumber();return size>=1&&size<=4096?size:null;
    }

    function put(ref,value){try{return writeRaw(ref,value);}catch(e){return false;}}
    function writeRaw(ref,value){
        if(!(value instanceof String)||value.length()>4096||!nativeHex(ref["sha256"])){return false;}
        var hash=new NativeWireHash();hash.put(value);var digest=hash.digest();
        var byteCount=hash.count;
        hash=null;
        if(byteCount<1||byteCount>4096||ref["decodedBytes"]!=null&&byteCount!=ref["decodedBytes"]||!digest.equals(ref["sha256"])){return false;}
        if(raw(ref)!=null){return true;}
        var index=indexRows();if(index==null){return false;}
        var record=indexRecord(ref["sha256"],byteCount);var wanted=record.slice(0,32);var total=byteCount;var next=[]b;
        for(var offset=0;offset<index.size();offset+=INDEX_ROW_BYTES){
            var size=binaryIndexSize(index,offset);if(size<1||size>4096){return false;}
            if(!index.slice(offset,offset+32).equals(wanted)){total+=size;next.addAll(index.slice(offset,offset+INDEX_ROW_BYTES));}
        }
        index=null;var retained=next;
        if(total>MAX_OBJECT_BYTES||next.size()/INDEX_ROW_BYTES>=MAX_ENTRIES){
            var pins=protectedHashes();retained=[]b;
            for(var offset=0;offset<next.size();offset+=INDEX_ROW_BYTES){
                var identity=binaryIndexDigest(next,offset);
                if((total>MAX_OBJECT_BYTES||(next.size()-offset+retained.size())/INDEX_ROW_BYTES>=MAX_ENTRIES)&&!pins.hasKey(identity)){
                    store.remove("sf.obj."+identity);total-=binaryIndexSize(next,offset);
                }else{retained.addAll(next.slice(offset,offset+INDEX_ROW_BYTES));}
            }
        }
        if(total>MAX_OBJECT_BYTES||retained.size()/INDEX_ROW_BYTES>=MAX_ENTRIES){return false;}
        retained.addAll(record);next=null;store.write("sf.objects",retained);
        var objectKey="sf.obj."+ref["sha256"];
        store.write(objectKey,value);
        // The input digest and byte count were checked before the write.
        // Exact readback equality preserves that proof without another hash.
        return value.equals(store.read(objectKey));
    }

}

// This scanner schedules only finite, same-host, digest-addressed provisional
// downloads. Full closed JSON/schema/selection validation remains foreground.
(:background, :extendedCode, :typecheck(false))
class NativeBatch {
    const EMPTY=0;const WAITING=1;const COMPLETE=2;const FAILED=3;
    var state=EMPTY;var store;var base;var immutable;var head=null;var refs=null;var verifiedPrefix=0;
    function initialize(adapter,url){store=adapter;base=url;immutable=new NativeImmutable(store);var value=store.read("sf.batch.head");if(value instanceof Dictionary&&value["base"] instanceof String&&value["base"].equals(base)){head=value;}}
    function serial(){return head!=null && (head["serial"] instanceof Number || head["serial"] instanceof Long) && head["serial"]>=0 ? head["serial"] : 0;}
    function pending(ref){var marker=store.read("sf.batch.pending");if(!(marker instanceof Dictionary)||!(marker["base"] instanceof String)||!marker["base"].equals(base)||marker["pending"]!=true){store.write("sf.batch.pending",{"base"=>base,"pending"=>true});}if(head["pending"]!=true){head["pending"]=true;store.write("sf.batch.head",head);}return ref;}
    // Settings switch schedules only this source-bound selected closure. The
    // existing immutable active/recovery pins survive an incomplete new view.
    // A quota failure between the two provisional writes is retryable: a matching
    // head is not evidence that its pending marker was persisted.
    function select(bridge){try{selectSource(bridge);state=head==null?EMPTY:WAITING;return true;}catch(e){state=FAILED;return false;}}
    function selectSource(bridge){
        var transfer=bridge["transfer"];if(transfer==null){return;}
        if(head!=null&&head["catalogDigest"] instanceof String&&head["catalogDigest"].equals(bridge["catalogDigest"])&&head["transfer"] instanceof Dictionary&&head["transfer"]["sha256"] instanceof String&&head["transfer"]["sha256"].equals(transfer["sha256"])){if(head["pending"]==true){var pending=store.read("sf.batch.pending");if(!(pending instanceof Dictionary)||!(pending["base"] instanceof String)||!pending["base"].equals(base)||pending["pending"]!=true){store.write("sf.batch.pending",{"base"=>base,"pending"=>true});}}return;}
        var revision=serial();head={"base"=>base,"catalogDigest"=>bridge["catalogDigest"],"transfer"=>transfer,"pending"=>true,"serial"=>revision};refs=null;verifiedPrefix=0;store.write("sf.batch.head",head);store.write("sf.batch.pending",{"base"=>base,"pending"=>true});
    }
    function parseIndex(raw){
        var prefix="\"objects\":[";var at=raw.find(prefix);if(at==null){throw new Lang.InvalidValueException("Batch objects absent");}at+=prefix.length();var rows=[];var total=0;var seen={};
        while(at<raw.length()&&!raw.substring(at,at+1).equals("]")){
            if(rows.size()>0){if(!raw.substring(at,at+1).equals(",")){throw new Lang.InvalidValueException("Batch comma");}at+=1;}
            if(at+70>=raw.length()||!raw.substring(at,at+1).equals("[")){throw new Lang.InvalidValueException("Batch row");}var kind=raw.substring(at+1,at+2);if(!kind.equals("0")&&!kind.equals("1")||!raw.substring(at+2,at+4).equals(",\"")){throw new Lang.InvalidValueException("Batch kind");}var digest=raw.substring(at+4,at+68);if(!nativeHex(digest)||!raw.substring(at+68,at+70).equals("\",")){throw new Lang.InvalidValueException("Batch digest");}at+=70;var start=at;while(at<raw.length()&&"0123456789".find(raw.substring(at,at+1))!=null){at+=1;}var number=raw.substring(start,at);if(number.length()==0||number.length()>4||number.substring(0,1).equals("0")||!raw.substring(at,at+1).equals("]")){throw new Lang.InvalidValueException("Batch size");}at+=1;var size=number.toNumber();if(size<1||size>4096||seen.hasKey(digest)){throw new Lang.InvalidValueException("Batch bound");}seen[digest]=true;total+=size;rows.add([kind.equals("1")?1:0,digest,size]);if(rows.size()>40||total>114688){throw new Lang.InvalidValueException("Batch complete bound");}
        }
        if(at>=raw.length()||!raw.substring(at,at+1).equals("]")){throw new Lang.InvalidValueException("Batch end");}return rows;
    }
    function reference(row){return {"path"=>(row[0]==1?"rasters/"+row[1]+".sfr":"descriptors/"+row[1]+".json"),"sha256"=>row[1],"decodedBytes"=>row[2]};}
    function durableRefs(rows){var result=[];for(var i=0;i<rows.size();i+=1){result.add(reference(rows[i]));}return result;}
    function sameRefs(rows){var saved=store.read("sf.batch.refs");if(!(saved instanceof Dictionary)||saved.size()!=4||!nativeSame(saved["catalogDigest"],head["catalogDigest"])||!nativeSame(saved["transferDigest"],head["transfer"]["sha256"])||!(saved["base"] instanceof String)||!saved["base"].equals(base)||!(saved["refs"] instanceof Array)||saved["refs"].size()!=rows.size()){return false;}for(var i=0;i<rows.size();i+=1){var a=saved["refs"][i];var b=reference(rows[i]);if(!(a instanceof Dictionary)||a.size()!=3||!(a["path"] instanceof String)||!a["path"].equals(b["path"])||!(a["sha256"] instanceof String)||!a["sha256"].equals(b["sha256"])||!(a["decodedBytes"] instanceof Number||a["decodedBytes"] instanceof Long)||a["decodedBytes"]!=b["decodedBytes"]){return false;}}return true;}
    // Prefix work is local to this event; the final scan rechecks the full
    // closure before completion, including already verified objects.
    function next(){
        try{var value=scan();state=head==null?EMPTY:(value==null?COMPLETE:WAITING);return value;}catch(e){state=FAILED;return null;}
    }
    function scan(){
        if(head==null){return null;}var catalog={"path"=>"wire3/catalogs/"+head["catalogDigest"]+".json","sha256"=>head["catalogDigest"],"decodedBytes"=>null};if(immutable.raw(catalog)==null){verifiedPrefix=0;return pending(catalog);}if(head["transfer"]!=null){if(refs==null){var raw=immutable.raw(head["transfer"]);if(raw==null){verifiedPrefix=0;return pending(head["transfer"]);}refs=parseIndex(raw);raw=null;verifiedPrefix=0;if(!sameRefs(refs)){store.write("sf.batch.refs",{"base"=>base,"catalogDigest"=>head["catalogDigest"],"transferDigest"=>head["transfer"]["sha256"],"refs"=>durableRefs(refs)});}}while(verifiedPrefix<refs.size()){if(immutable.raw(reference(refs[verifiedPrefix]))==null){return pending(reference(refs[verifiedPrefix]));}verifiedPrefix+=1;}if(immutable.raw(catalog)==null){verifiedPrefix=0;return pending(catalog);}if(immutable.raw(head["transfer"])==null){verifiedPrefix=0;return pending(head["transfer"]);}for(var j=0;j<refs.size();j+=1){if(immutable.raw(reference(refs[j]))==null){verifiedPrefix=0;return pending(reference(refs[j]));}}}var marker=store.read("sf.batch.pending");var wasPending=marker instanceof Dictionary&&marker["base"] instanceof String&&marker["base"].equals(base)&&marker["pending"]==true;if(head["pending"]!=false||wasPending){head["serial"]=serial()+1;head["pending"]=false;head.remove("refs");store.write("sf.batch.head",head);}if(!(marker instanceof Dictionary)||!(marker["base"] instanceof String)||!marker["base"].equals(base)||marker["pending"]!=false){store.write("sf.batch.pending",{"base"=>base,"pending"=>false});}verifiedPrefix=0;return null;
    }
}
