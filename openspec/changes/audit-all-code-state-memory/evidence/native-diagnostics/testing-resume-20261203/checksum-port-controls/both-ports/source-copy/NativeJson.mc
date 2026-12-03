import Toybox.Cryptography;
import Toybox.Lang;
import Toybox.StringUtil;

// JSON integers need not fit the VM's arithmetic types. Keep an overflow
// token as its exact canonical decimal lexeme. Domain validators must choose
// explicitly whether that field is metadata or a bounded arithmetic value.
(:background, :typecheck(false))
class NativeIntegerLexeme {
    var text;
    function initialize(value){text=value;}
    function nonnegative(){return !text.substring(0,1).equals("-");}
}

// Shared lexical helpers for the single resumable descriptor parser.
// Accepted schedules use the publisher's positional JSON snapshot directly.
(:background, :extendedCode, :typecheck(false))
class NativeJson {
    var source;var index;var nodes;var feedMode=false;var rootOwner=null;var nodeOwner=null;var commonKeys=[];var path="";
    function initialize(){source="";index=0;nodes=0;}
    function fail(){throw new Lang.InvalidValueException("Invalid bounded JSON");}
    function byteSize(value){var total=0;for(var i=0;i<value.length();i+=64){var end=i+64;if(end>value.length()){end=value.length();}total+=StringUtil.convertEncodedString(value.substring(i,end),{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_PLAIN_TEXT,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:encoding=>StringUtil.CHAR_ENCODING_UTF8}).size();}return total;}
    function peek(){return index<source.length()?source.substring(index,index+1):"";}
    function white(){if(feedMode){return;}while(index<source.length()&&(peek().equals(" ")||peek().equals("\n")||peek().equals("\r")||peek().equals("\t"))){index+=1;}}
    function need(c){if(index>=source.length()||!source.substring(index,index+1).equals(c)){fail();}index+=1;}
    function digit(c){return !c.equals("")&&"0123456789".find(c)!=null;}
    function literal(text){if(index+text.length()>source.length()||!source.substring(index,index+text.length()).equals(text)){fail();}index+=text.length();}
    function hex4(){var n=0;for(var i=0;i<4;i+=1){var c=peek().toLower();var v="0123456789abcdef".find(c);if(c.equals("")||v==null){fail();}n=n*16+v;index+=1;}return n;}
}

(:background, :typecheck(false))
class NativeWireHash {
    var hash;var count=0;var buffer="";
    function initialize(){hash=new Cryptography.Hash({:algorithm=>Cryptography.HASH_SHA256});}
    function flush(){if(buffer.length()==0){return;}var b=StringUtil.convertEncodedString(buffer,{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_PLAIN_TEXT,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:encoding=>StringUtil.CHAR_ENCODING_UTF8});hash.update(b);count+=b.size();if(count>65536){throw new Lang.InvalidValueException("Canonical byte bound");}buffer="";}
    function put(text){
        if(buffer.length()+text.length()<=256){buffer+=text;return;}
        flush();for(var i=0;i<text.length();i+=256){var end=i+256;if(end>text.length()){end=text.length();}buffer=text.substring(i,end);flush();}
    }
    function range(text,start,end){while(start<end){var next=start+256;if(next>end){next=end;}put(text.substring(start,next));start=next;}}
    function update(bytes){hash.update(bytes);count+=bytes.size();if(count>65536){throw new Lang.InvalidValueException("Canonical byte bound");}}
    function scalar(value){if(value==null){put("null");}else if(value instanceof String){quoted(value);}else if(value instanceof Number||value instanceof Long){put(value.toString());}else{throw new Lang.InvalidValueException("Invalid scalar");}}
    function quoted(text){
        var chars=text.toCharArray();var special=false;for(var i=0;i<chars.size();i+=1){var n=chars[i].toNumber();if(n<32||n==34||n==92){special=true;break;}}
        if(!special){put("\""+text+"\"");return;}
        put("\"");var start=0;for(var j=0;j<chars.size();j+=1){var n=chars[j].toNumber();if(n<32||n==34||n==92){put(text.substring(start,j));if(n==34||n==92){put("\\"+chars[j].toString());}else if(n==8){put("\\b");}else if(n==9){put("\\t");}else if(n==10){put("\\n");}else if(n==12){put("\\f");}else if(n==13){put("\\r");}else{put("\\u"+n.format("%04x"));}start=j+1;}}put(text.substring(start,text.length()));put("\"");
    }
    function digest(){flush();return StringUtil.convertEncodedString(hash.digest(),{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_HEX}).toLower();}
}

(:typecheck(false))
class NativeCanonical extends NativeWireHash {
    var nodes=0;
    function initialize(){NativeWireHash.initialize();}
    function emit(value){write(value,0);}
    function write(value,depth){
        nodes+=1;if(depth>16||nodes>20000){throw new Lang.InvalidValueException("Canonical work bound");}
        if(value==null){put("null");}else if(value instanceof String){quoted(value);}else if(value instanceof Boolean){put(value?"true":"false");}
        else if(value instanceof Number||value instanceof Long){put(value.toString());}
        else if(value instanceof NativeIntegerLexeme){put(value.text);}
        else if(value instanceof Array){put("[");for(var i=0;i<value.size();i+=1){if(i>0){put(",");}write(value[i],depth+1);}put("]");}
        else if(value instanceof Dictionary){var keys=value.keys();for(var k=0;k<keys.size();k+=1){if(!(keys[k] instanceof String)){throw new Lang.InvalidValueException("Canonical key type");}}keys.sort(null);put("{");for(var j=0;j<keys.size();j+=1){if(j>0){put(",");}quoted(keys[j]);put(":");write(value[keys[j]],depth+1);}put("}");}
        else{throw new Lang.InvalidValueException("Unsupported canonical type");}
    }
}

// Native canonical HEX round-trip avoids hundreds of per-character VM calls.
// Decoder permissiveness cannot admit punctuation/case: exact re-encoding wins.
(:background, :typecheck(false))
function nativeHex(value){
    if(!(value instanceof String)||value.length()!=64){return false;}
    try{var bytes=StringUtil.convertEncodedString(value,{:fromRepresentation=>StringUtil.REPRESENTATION_STRING_HEX,:toRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY});var encoded=StringUtil.convertEncodedString(bytes,{:fromRepresentation=>StringUtil.REPRESENTATION_BYTE_ARRAY,:toRepresentation=>StringUtil.REPRESENTATION_STRING_HEX});return bytes.size()==32&&encoded.toLower().equals(value);}catch(e){return false;}
}

(:background, :typecheck(false))
function nativeSpace(n){return n<=32||n==133||n==160||n==5760||n>=8192&&n<=8202||n==8232||n==8233||n==8239||n==8287||n==12288;}
(:background, :typecheck(false))
function nativeNormalizedEdges(value){if(!(value instanceof String)||value.length()==0){return false;}var first=value.substring(0,1).toCharArray()[0].toNumber();var last=value.substring(value.length()-1,value.length()).toCharArray()[0].toNumber();return !nativeSpace(first)&&!nativeSpace(last);}
