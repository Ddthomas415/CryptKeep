// Offline logic test only: evaluates the rule body with a fake polkit object. Not an effective-policy check.
const fs = require('fs'); let rule;
const polkit = { Result: {YES:'yes', NO:'no', NOT_HANDLED:'not_handled'}, addRule: f => { rule = f; } };
new Function('polkit', fs.readFileSync(process.argv[2], 'utf8'))(polkit);
const six = ["breakout-default-btc-paper.service","breakout-default-btc-strategy.service","publisher.service","rules-refresh.service","rules-refresh.timer"].map(u=>"cbp-smoke-sm261129d01-"+u).concat(["cbp-smoke-sm261129d01.target"]);
const A = (id, user, d) => rule({id, lookup: k => d[k]}, {user});
const M = "org.freedesktop.systemd1.manage-units"; let bad = 0, n = 0;
const expect = (got, want, what) => { n++; if (got !== want) { bad++; console.log("FAIL", what, got, "!=", want); } };
for (const u of six) {
  expect(A(M,"cbp-smoke-stop",{unit:u,verb:"stop"}), "yes", "stop "+u);
  for (const v of ["start","restart","reload-or-restart","try-restart","reload"]) expect(A(M,"cbp-smoke-stop",{unit:u,verb:v}), "no", v+" "+u);
  expect(A(M,"cbp-ga-paper",{unit:u,verb:"stop"}), "not_handled", "paper user stop "+u);
}
for (const u of ["cbp-smoke-sm261129d01-cutoff.timer","cbp-smoke-sm261129d01-cutoff.service","ssh.service","cbp-smoke-sm261126a7d9.target","cbp-group-a-x.target","cbp-smoke-sm261129d01-publisher.service.bak"])
  expect(A(M,"cbp-smoke-stop",{unit:u,verb:"stop"}), "no", "stop other "+u);
expect(A(M,"cbp-smoke-stop",{}), "no", "missing details");
expect(A(M,"cbp-smoke-stop",{unit:six[0]}), "no", "missing verb");
expect(A("org.freedesktop.systemd1.manage-unit-files","cbp-smoke-stop",{}), "not_handled", "unit-files action");
expect(A("org.freedesktop.systemd1.reload-daemon","cbp-smoke-stop",{}), "not_handled", "reload-daemon action");
console.log(`polkit rule logic: ${n-bad}/${n} expected outcomes`);
process.exit(bad ? 1 : 0);
