// Verification for the Snapchat 14.35.1.0 APK or 14.37.0.56 full merge.
// Run using the Morphe Desktop JAR (includes dexlib2):
// java -Xmx3g -cp morphe-desktop.jar tools/VerifyFeedAds.java original.apk patched.apk
// Compares class and method sets, implemented-method instruction sequences and
// operand values except absolute offsets. Also checks branch destinations for the
// intentionally modified method. Does not compare all class metadata, try/catch
// data, switch payloads or baseline profiles; run the resource verifier separately.
import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.iface.*;
import com.android.tools.smali.dexlib2.iface.instruction.*;
import com.android.tools.smali.dexlib2.iface.reference.*;
import java.io.File;
import java.util.*;
class VerifyFeedAds {
 static final String ORIGINAL="Lcd0;->a(Llii0;Ltg0;Ltg0;)Lo5s;";
 static Map<String,ClassDef> classes(String file)throws Exception{
  var d=DexFileFactory.loadDexContainer(new File(file),null);
  Map<String,ClassDef> result=new HashMap<>();
  for(var n:d.getDexEntryNames()) for(var c:d.getEntry(n).getDexFile().getClasses()){
    if(result.put(c.getType(),c)!=null)throw new Exception("Duplicate class "+c.getType());
  }
  return result;
 }
 static List<Instruction> insns(Method m){
  List<Instruction> list=new ArrayList<>();for(var ins:m.getImplementation().getInstructions())list.add(ins);return list;
 }
 // Compare branch destinations by instruction index, since insertions and jumbo
 // strings can legitimately change code-unit offsets.
 static Map<Integer,Integer> addresses(List<Instruction> code) {
  Map<Integer,Integer> result=new HashMap<>(); int address=0;
  for(int i=0;i<code.size();i++){result.put(address,i);address+=code.get(i).getCodeUnits();}
  return result;
 }
 static void checkBranches(List<Instruction> old,List<Instruction> now) throws Exception {
  var a=addresses(old); var b=addresses(now);
  int oldAddr=0,newAddr=0;
  for(int i=0;i<old.size();i++){
   int j=i+(i>=84?1:0)+(i>=96?1:0);
   if(i==84||i==96)newAddr+=now.get(j-1).getCodeUnits();
   var x=old.get(i);var y=now.get(j);
   if(x instanceof OffsetInstruction ox && y instanceof OffsetInstruction oy){
    Integer oldTarget=a.get(oldAddr+ox.getCodeOffset()),newTarget=b.get(newAddr+oy.getCodeOffset());
    if(oldTarget==null||newTarget==null)throw new Exception("Invalid branch");
    int expected=oldTarget+(oldTarget>=84?1:0)+(oldTarget>=96?1:0);
    if(newTarget!=expected)throw new Exception("Unexpected branch destination at "+i);
   }
   oldAddr+=x.getCodeUnits();newAddr+=y.getCodeUnits();
  }
 }
 static String key(Instruction x){
  String opcode=x.getOpcode().name().replace("CONST_STRING_JUMBO","CONST_STRING");
  StringBuilder s=new StringBuilder(opcode);
  if(x instanceof ReferenceInstruction r)s.append(" ").append(r.getReference());
  if(x instanceof FiveRegisterInstruction r)s.append(" ").append(r.getRegisterC()).append(",").append(r.getRegisterD()).append(",").append(r.getRegisterE()).append(",").append(r.getRegisterF()).append(",").append(r.getRegisterG()).append(",").append(r.getRegisterCount());
  else if(x instanceof RegisterRangeInstruction r)s.append(" ").append(r.getStartRegister()).append(",").append(r.getRegisterCount());
  else{
   if(x instanceof OneRegisterInstruction r)s.append(" ").append(r.getRegisterA());
   if(x instanceof TwoRegisterInstruction r)s.append(" ").append(r.getRegisterB());
   if(x instanceof ThreeRegisterInstruction r)s.append(" ").append(r.getRegisterC());
  }
  if(x instanceof WideLiteralInstruction r)s.append(" ").append(r.getWideLiteral());
  return s.toString();
 }
 public static void main(String[] args)throws Exception{
  if(args.length<2 || args.length>3 || (args.length==3 && !args[2].equals("14.37.0.56")))
   throw new IllegalArgumentException("original.apk patched.apk [14.37.0.56]");
  String target=args.length==3?"Led0;->a(Lyeh0;Lvg0;Lvg0;)Lr3r;":ORIGINAL;
  var orig=classes(args[0]);var dst=classes(args[1]);
  if(!orig.keySet().equals(dst.keySet()))throw new Exception("Class list changed");
  int count=0,changed=0;List<String> others=new ArrayList<>();
  for(var type:orig.keySet()){
   var a=orig.get(type);var b=dst.get(type);
   var methods=new HashMap<String,Method>();for(var m:b.getMethods())methods.put(m.toString(),m);
   for(var m:a.getMethods()){
    var n=methods.remove(m.toString());if(n==null)throw new Exception("Removed method "+m);
    if(m.getImplementation()==null){if(n.getImplementation()!=null)throw new Exception("New implementation "+m);continue;}
    if(n.getImplementation()==null)throw new Exception("Lost implementation "+m);
    count++;
    var old=insns(m);var now=insns(n);
    if(m.toString().equals(target)){
     if(now.size()!=old.size()+2||!key(now.get(84)).equals("CONST_4 5 0")||!key(now.get(97)).equals("CONST_4 4 0"))throw new Exception("Expected exact two instructions not found");
     checkBranches(old,now);
     now.remove(97);now.remove(84);changed++;
    }
    if(old.size()!=now.size()||m.getImplementation().getRegisterCount()!=n.getImplementation().getRegisterCount()){others.add(m.toString());continue;}
    for(int i=0;i<old.size();i++) if(!key(old.get(i)).equals(key(now.get(i)))){others.add(m.toString());break;}
   }
   if(!methods.isEmpty())throw new Exception("Added methods "+type);
  }
  System.out.println("Classes "+orig.size()+", implemented methods "+count+", deliberate changes "+changed+", other instruction differences "+others.size());
  for(var m:others.stream().limit(10).toList())System.out.println(m);
  if(changed!=1||!others.isEmpty())throw new Exception("Unexpected method changes");
 }
}
