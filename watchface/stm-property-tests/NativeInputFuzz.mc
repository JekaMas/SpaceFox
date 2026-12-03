import Toybox.Lang;
import Toybox.Test;
// Current input owners, exercised with complete real grammars and deterministic
// mutations. A supplied clock controls decoder slice time. No network or SDK
// storage is consulted and verify-only raster decoding allocates no bitmap.
(:test,:typecheck(false)) class FuzzSfrDecoder extends NativeSfrDecoder {
 var ticks=0;
 function initialize(store,descriptor){NativeSfrDecoder.initialize(store,descriptor);}
 function nowMillis(){ticks+=1;return ticks;}
}
(:test,:typecheck(false)) function fuzzJson(raw,expected,number){
 var parser=new NativeIncrementalJson();parser.feedMode=true;var accepted=false;var steps=0;var workExceeded=false;
 try{parser.begin(raw,4096);while(!parser.step()){steps+=1;if(steps>raw.length()*4+32){workExceeded=true;break;}}accepted=!workExceeded;}catch(e){}
 Test.assertMessage(!workExceeded,"parser work bound");
 Test.assertMessage(accepted==expected,"JSON acceptance number="+number+" raw="+raw);
 if(expected){Test.assert(parser.result["a"][2]==number&&parser.result["b"].equals("SpaceFox"));}
 parser.dispose();Test.assert(parser.source.equals("")&&parser.stack==null&&parser.result==null&&parser.nodeOwner==null&&parser.rootOwner==null);
}
(:test,:typecheck(false)) function fuzzRaster(raw,expected){
 var hash=new NativeWireHash();hash.put(raw);var digest=hash.digest();var store=new PbtMemoryStore();store.write("sf.obj."+digest,raw);
 var descriptor={"canvas"=>[2,2],"channels"=>4,"pixelSha256"=>"fb3a6a641bbce9b762a240d320a72e963ebbfd6d38cf17e86f37f165574bdbe0","shards"=>[[1,sfrCompactDigest(digest),hash.count]],"__verifyOnly"=>true};
 var decoder=new FuzzSfrDecoder(store,descriptor);var accepted=false;var steps=0;var workExceeded=false;
 try{while(!decoder.step()){steps+=1;if(steps>20){workExceeded=true;break;}}accepted=!workExceeded;}catch(e){}
 Test.assertMessage(!workExceeded,"decoder work bound");
 Test.assertMessage(accepted==expected,"raster acceptance raw="+raw);
 if(expected){Test.assertMessage(decoder.ticks>0,"decoder slice must use the supplied clock");}
 Test.assert(decoder.bitmap==null&&decoder.dc==null&&decoder.outlineBitmap==null);
 decoder.dispose();Test.assert(decoder.descriptor==null&&decoder.immutable==null&&decoder.data==null&&decoder.block==null&&decoder.hash==null&&decoder.row.size()==0);
}
(:test,:typecheck(false)) function nativeInputFuzzBatch(logger){
 Test.assert(animationDescriptorShapesRecover(logger));
 Test.assert(storedSnapshotCellShapesRecover(logger));
 Test.assert(storedPacketPointShapesRecover(logger));
 Test.assert(storedUpcomingPointShapesRecover(logger));
 var jsonCases=0;var rasterCases=0;
 for(var seed=1;seed<=64;seed+=1){var random=new OwnerRandom(seed);var n=random.draw(100000);var raw="{\"a\":[true,null,"+n+"],\"b\":\"SpaceFox\"}";
  fuzzJson(raw,true,n);jsonCases+=1;
  // Every proper prefix of this object is incomplete, including empty input.
  for(var end=0;end<raw.length();end+=1){fuzzJson(raw.substring(0,end),false,n);jsonCases+=1;}
  // Canonical descriptors forbid inserted raw control bytes at every offset.
  for(var at=0;at<=raw.length();at+=1){var bad=raw.substring(0,at)+10.toChar().toString()+raw.substring(at,raw.length());fuzzJson(bad,false,n);jsonCases+=1;}
 }
 var valid="SFR1:0:2:Af8AAP+B";fuzzRaster(valid,true);rasterCases+=1;
 for(var end=0;end<valid.length();end+=1){fuzzRaster(valid.substring(0,end),false);rasterCases+=1;}
 for(var at=0;at<valid.length();at+=1){fuzzRaster(valid.substring(0,at)+"?"+valid.substring(at+1,valid.length()),false);rasterCases+=1;}
 // One fresh valid object after the entire refusal corpus establishes recovery.
 fuzzRaster(valid,true);fuzzJson("{\"a\":[true,null,7],\"b\":\"SpaceFox\"}",true,7);
 logger.debug("NATIVE_INPUT_FUZZ json="+jsonCases+" raster="+rasterCases+" complete_prefix_control_mutations=true recovery=true");return true;
}
(:test,:typecheck(false)) function parserDisposeReleasesOwnedBuffers(logger){
 var parser=new NativeIncrementalJson();parser.begin("{\"a\":\"abc\\\"def\"}",4096);while(!parser.step()){}
 parser.dispose();Test.assertMessage(parser.token==null&&parser.tokenPurpose==null&&parser.tokenResult.equals("")&&parser.source.equals("")&&parser.path.equals("")&&parser.stack==null&&parser.result==null&&parser.rootOwner==null&&parser.nodeOwner==null,"disposed parser must release owned token/result buffers");return true;
}

(:test,:typecheck(false)) function digestLexicalScanPreservesCanonicalIdentity(logger){
 var base="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
 Test.assert(nativeHex(base));Test.assert(!nativeHex(null)&&!nativeHex(7)&&!nativeHex(base+"0")&&!nativeHex(base.substring(1,64)));
 var rejected=[0,9,10,32,47,58,64,65,70,71,96,103,127,233,0x4e2d];var count=0;
 for(var at=0;at<64;at+=1){
  for(var i=0;i<rejected.size();i+=1){var value=base.substring(0,at)+rejected[i].toChar().toString()+base.substring(at+1,64);Test.assertMessage(!nativeHex(value),"noncanonical digest at="+at+" code="+rejected[i]);count+=1;}
 }
 logger.debug("DIGEST_LEXICAL refusals="+count+" exact_lowercase_ascii=true");return true;
}
(:test,:typecheck(false)) function parserRestartDropsPartialToken(logger){
 var parser=new NativeIncrementalJson();var text="{\"a\":\"abc\\\"";for(var i=0;i<32;i+=1){text+="0123456789abcdef";}text+="\"}";
 parser.begin(text,4096);var steps=0;while(parser.tokenResult.length()==0&&steps<100){parser.step();steps+=1;}
 Test.assertMessage(parser.tokenResult.length()>0,"partial escaped token must be reached");
 parser.begin("7",4096);Test.assert(parser.tokenPurpose==null&&parser.tokenResult.equals("")&&parser.tokenStart==0&&parser.tokenSegment==0);
 while(!parser.step()){}Test.assert(parser.result==7);parser.dispose();return true;
}
