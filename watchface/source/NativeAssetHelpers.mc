import Toybox.Lang;

(:background, :extendedCode, :typecheck(false))
function nativeSame(a,b){
    if(a==null||b==null){return a==null&&b==null;}
    if(a instanceof String){return b instanceof String&&a.equals(b);}
    if(a instanceof Number||a instanceof Long){return (b instanceof Number||b instanceof Long)&&a==b;}
    if(a instanceof Boolean){return b instanceof Boolean&&a==b;}
    if(a instanceof Array){if(!(b instanceof Array)||a.size()!=b.size()){return false;}for(var i=0;i<a.size();i+=1){if(!nativeSame(a[i],b[i])){return false;}}return true;}
    if(a instanceof Dictionary){if(!(b instanceof Dictionary)||a.size()!=b.size()){return false;}var keys=a.keys();for(var j=0;j<keys.size();j+=1){if(!b.hasKey(keys[j])||!nativeSame(a[keys[j]],b[keys[j]])){return false;}}return true;}return false;
}

(:extendedCode, :typecheck(false))
class NativeDescriptorHashJob {
    var text;var wire;var cursor=0;var limit;var result=null;var byteCount=0;
    function initialize(value){text=value;limit=value.length();wire=new NativeWireHash();}
    function step(){
        var work=0;
        while(work<4){
            work+=1;
            if(cursor<limit){var end=cursor+128;if(end>limit){end=limit;}wire.put(text.substring(cursor,end));cursor=end;continue;}
            result=wire.digest();byteCount=wire.count;text=null;wire=null;return true;
        }
        return false;
    }
}
