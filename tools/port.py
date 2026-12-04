"""Build public/index.html (Firebase version) from the artifact source src/index.src.html.
The artifact talks to claude.use("db"); here the same calls go to Firestore (compat API is call-compatible),
and sign-in uses Firebase Auth: login ID MG001 -> mg001@mark-gets.app, password derived from the PIN."""
import sys,re,os
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=open(os.path.join(root,'src/index.src.html'),encoding='utf-8').read()
logo=open(os.path.join(root,'src/logo.b64')).read().strip()
s=s.replace('__LOGO__',logo)
def R(a,b,n=1):
    global s
    c=s.count(a)
    if c!=n: sys.exit(f'port: expected {n} match(es), found {c}: {a[:80]!r}')
    s=s.replace(a,b)
# Firebase SDK + shim for claude.use()
R('<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js"></script>',
'''<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.5/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.5/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.5/firebase-firestore-compat.js"></script>
<script src="firebase-config.js"></script>
<script>
firebase.initializeApp(window.FIREBASE_CONFIG);
const FDB=firebase.firestore();
try{FDB.enablePersistence({synchronizeTabs:true}).catch(()=>{})}catch(e){}
const authEmail=id=>String(id).trim().toLowerCase()+"@mark-gets.app";
const authPass=pin=>"mg-"+String(pin).trim()+"-pos";
/* same calls the artifact makes; db goes to Firestore, downloads become a normal file download */
window.claude={use:async k=>k==="db"?FDB:k==="downloads"?{save:async({filename,data})=>{const u=URL.createObjectURL(data),a=document.createElement("a");a.href=u;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000)}}:null};
</script>''')
# sign in with Firebase Auth
a=s.index('async function tryLogin(id,pin){');b=s.index('function nextStaffId()')
s=s[:a]+'''async function tryLogin(id,pin){id=String(id).trim().toUpperCase();
 try{await firebase.auth().signInWithEmailAndPassword(authEmail(id),authPass(pin))}
 catch(e){const c=e&&e.code||"";if(c==="auth/too-many-requests")return {err:"Too many tries. Wait a few minutes and try again"};
  if(c==="auth/network-request-failed")return {err:"No internet connection"};return {err:"Wrong ID or PIN"}}
 const st=await staffDoc(id);
 if(!st||st.active===false){await firebase.auth().signOut();return {err:st?"This account is disabled":"This ID has no staff profile. Ask the owner"}}
 return {me:st}}
'''+s[b:]
# staff: new logins are created in Firebase Auth; a PIN can be changed only by its own staff member
R('''  const n=Object.assign({},x||{createdAt:Date.now()},{id,name,role,active});if(pin)n.pinHash=await pinHash(id,pin);
  const b=$("#ms");b.disabled=true;''','''  if(!isNew&&pin&&id!==S.me.id){toast("Only "+id+" can change their own PIN (Settings → Staff → their name, after they sign in)");return}
  const n=Object.assign({},x||{createdAt:Date.now()},{id,name,role,active});delete n.pinHash;
  const b=$("#ms");b.disabled=true;
  try{if(isNew){const sec=firebase.apps.find(a=>a.name==="staffmaker")||firebase.initializeApp(window.FIREBASE_CONFIG,"staffmaker");
    await sec.auth().createUserWithEmailAndPassword(authEmail(id),authPass(pin));await sec.auth().signOut()}
   else if(pin)await firebase.auth().currentUser.updatePassword(authPass(pin))}
  catch(e){b.disabled=false;const c=e&&e.code||"";toast(c==="auth/email-already-in-use"?"This ID already has a login. Use another ID":c==="auth/requires-recent-login"?"Sign out and in again, then change your PIN":"Couldn’t create the login");return}''')
R('''<div><label for="stp">${isNew?"PIN (4–6 digits)":"New PIN (leave blank to keep)"}</label><input id="stp" inputmode="numeric" autocomplete="new-password"></div>''',
'''<div><label for="stp">${isNew?"PIN (4–6 digits)":d.id===S.me.id?"New PIN (leave blank to keep)":"PIN (only "+esc(d.id)+" can change it)"}</label><input id="stp" inputmode="numeric" autocomplete="new-password" ${!isNew&&d.id!==S.me.id?"disabled":""}></div>''')
# sign out: end the Firebase session and start clean
R('function signOut(){S.me=null;draft=null;hideCombo();loginView()}','function signOut(){S.me=null;draft=null;try{hideCombo()}catch(e){}firebase.auth().signOut().finally(()=>{location.hash="";location.reload()})}')
# boot: wait for the saved Firebase session
R(''' db=await claude.use("db");
 if(!db){$("#app").innerHTML='<div class="login"><div class="empty">Can’t reach the database. Refresh the page, or open the link while signed in to Claude</div></div>';return}
 const id=await rememberedUser();const me=id?await staffDoc(id):null;
 if(me&&me.active!==false){S.me=me;start()}else loginView()})();''',''' db=await claude.use("db");
 const u=await new Promise(r=>{const off=firebase.auth().onAuthStateChanged(x=>{off();r(x)})});
 const me=u&&u.email?await staffDoc(u.email.split("@")[0]):null;
 if(me&&me.active!==false){S.me=me;start()}else{if(u)await firebase.auth().signOut();loginView()}})();''')
s=s.replace("Refresh the page, or open the link while signed in to Claude","Refresh the page")
open(os.path.join(root,'public/index.html'),'w',encoding='utf-8').write(s)
print('public/index.html',len(s))
