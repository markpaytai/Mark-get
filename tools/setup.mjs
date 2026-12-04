// Runs in GitHub Actions with the service account:
// 1) finds (or creates) the project's web app and writes public/firebase-config.js
// 2) makes sure every login in tools/users.json exists. A new login gets the PIN from users.json;
//    an existing login keeps its PIN (staff change their own PIN in the app).
// 3) gives each of those logins a staff profile if it has none (role from users.json).
import { execSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import admin from "firebase-admin";
const sa = JSON.parse(readFileSync(process.env.GOOGLE_APPLICATION_CREDENTIALS, "utf8"));
const P = sa.project_id;
const fb = (a) => JSON.parse(execSync(`npx -y firebase-tools@13 ${a} --project ${P} --json`, { encoding: "utf8" }));
let apps = fb("apps:list WEB").result || [];
if (!apps.length) { fb('apps:create WEB "Mark-Gets POS"'); apps = fb("apps:list WEB").result || []; }
const cfg = fb(`apps:sdkconfig WEB ${apps[0].appId}`).result.sdkConfig;
writeFileSync("public/firebase-config.js", "window.FIREBASE_CONFIG=" + JSON.stringify(cfg) + ";\n");
admin.initializeApp({ credential: admin.credential.cert(sa) });
const fs = admin.firestore();
for (const u of JSON.parse(readFileSync("tools/users.json", "utf8"))) {
  const id = String(u.id).toUpperCase(), email = id.toLowerCase() + "@mark-gets.app";
  try { await admin.auth().getUserByEmail(email); console.log("login exists (PIN unchanged):", id); }
  catch (e) {
    if (e.code !== "auth/user-not-found") throw e;
    await admin.auth().createUser({ email, password: "mg-" + u.pin + "-pos", displayName: u.name });
    console.log("login created:", id);
  }
  const ref = fs.doc("staff/" + id);
  if (!(await ref.get()).exists) {
    await ref.set({ id, name: u.name, role: u.role || "staff", active: true, createdAt: Date.now() });
    console.log("staff profile created:", id, u.role || "staff");
  }
}
console.log("project:", P);
