// Live-browser regression against a temporary Flask and SQLite instance.
const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {once} = require("node:events");
const readline = require("node:readline");
const {chromium} = require("playwright");

const repo = path.resolve(__dirname, "..");
const target = process.argv[2] && path.resolve(process.argv[2]);
const fixture = path.join(repo, "data/samples/json/catalog-web-v2.json");
const root = fs.mkdtempSync(path.join(os.tmpdir(), "heritage-browser-"));
const python = process.env.HERITAGE_TEST_PYTHON || "python";
const command = [
  "import json,sys",
  "from pathlib import Path",
  "from werkzeug.serving import make_server",
  "from scripts.seed_data import seed_database",
  "from app import create_app",
  "folder = Path(sys.argv[1])",
  "db = folder / 'browser.db'",
  "accounts = seed_database(db).credentials_file",
  "app = create_app({'TESTING':True,'DATABASE':db,'ARCHIVE_MEDIA_ROOT':Path('data/samples/media').resolve()})",
  "server = make_server('127.0.0.1',0,app)",
  "print(json.dumps({'port':server.server_port,'accounts':str(accounts)}),flush=True)",
  "server.serve_forever()",
].join("\n");

function utcDay(offset) {
  return new Date(Date.now() + offset * 86400000).toISOString().slice(0,10);
}

async function main() {
  const server = spawn(python, ["-u", "-c", command, root], {cwd:repo, stdio:["ignore","pipe","inherit"]});
  const lines = readline.createInterface({input:server.stdout});
  let browser;
  try {
    const startup = await Promise.race([once(lines, "line"), once(server, "exit").then(() => {
      throw new Error("Flask exited before startup");
    })]);
    const info = JSON.parse(startup[0]);
    const accounts = Object.fromEntries(fs.readFileSync(info.accounts,"utf8").split(/\r?\n/)
      .filter(line => line && !line.startsWith("#")).map(line => line.split("=")));
    const baseURL = "http://127.0.0.1:" + info.port;
    browser = await chromium.launch({headless:true, executablePath:process.env.HERITAGE_TEST_BROWSER});
    if (target) fs.mkdirSync(target,{recursive:true});
    const failures = [];
    async function login(username) {
      const context = await browser.newContext({baseURL,viewport:{width:1440,height:1000},locale:"zh-CN"});
      const page = await context.newPage();
      page.on("pageerror", error => failures.push(error.message));
      await page.goto("/login");
      await page.locator('[name="username"]').fill(username);
      await page.locator('[name="password"]').fill(accounts[username.toUpperCase()]);
      await page.getByRole("button",{name:"登录",exact:true}).click();
      await page.waitForURL(baseURL + "/");
      return page;
    }
    async function shot(page,name) {
      if (target) await page.screenshot({path:path.join(target,name+".png"),animations:"disabled"});
    }
    const user = await login("demo_user01");
    await user.locator('[data-analytics-graphs][aria-busy="false"]').waitFor();
    await shot(user,"01-home");
    await user.getByRole("link",{name:"非遗项目",exact:false}).first().click();
    await user.locator("tbody tr").first().waitFor();
    await shot(user,"02-catalog");

    await user.getByRole("link",{name:"智能检索"}).click();
    await user.locator('[name="category"] option[value="传统技艺"]').waitFor({state:"attached"});
    await shot(user,"03-search");
    await user.locator('[name="q"]').fill("晴溪云箔档案照片");
    await user.locator('[name="category"]').selectOption("传统技艺");
    await user.locator('[name="media_type"]').selectOption("image");
    await user.getByRole("button",{name:"检索作品"}).click();
    const chosen = user.locator(".result-card").first();
    await chosen.waitFor();
    assert.match(await chosen.innerText(), /WRK-000001/);
    await shot(user,"04-search-results");
    await chosen.getByRole("link",{name:"查看资源详情"}).click();
    await user.locator("[data-related-items] li").first().waitFor();
    await user.getByRole("link",{name:"查看关联图"}).click();
    await user.locator("[data-path-list] li").first().waitFor();
    const drawn = await user.locator("canvas").evaluate(canvas => canvas.toDataURL().length);
    assert.ok(drawn > 10000);
    await shot(user,"05-relations");
    await user.goBack();
    await user.getByRole("link",{name:"发起授权申请"}).click();
    const dialog = user.getByRole("dialog");
    await dialog.locator('[name="purpose"]').fill("纸带编排课程示范");
    await dialog.locator('[name="usage_scope"]').fill("课堂讲解与课程报告插图");
    await dialog.locator('[name="requested_start_on"]').fill(utcDay(0));
    await dialog.locator('[name="requested_end_on"]').fill(utcDay(21));
    const submitted = user.waitForResponse(response => response.request().method() === "POST" && response.url().endsWith("/api/authorizations"));
    await dialog.getByRole("button",{name:"提交申请",exact:true}).click();
    const request = await (await submitted).json();
    assert.ok(request.application_id);

    const expert = await login("demo_expert01");
    await expert.goto("/ui/reviews");
    const reviewRow = expert.locator("tbody tr").filter({hasText:request.application_no});
    if (!(await reviewRow.count())) {
      // Pending queue is chronological. Search the last page for the new request.
      await expert.waitForFunction(() => document.querySelector("[data-page-summary]").textContent.includes("共"));
      while (await expert.locator("[data-next]").isEnabled() && !(await reviewRow.count())) {
        const list = expert.waitForResponse(r => r.url().includes("/api/authorizations/pending?"));
        await expert.locator("[data-next]").click();
        await list;
        await expert.locator("tbody").waitFor();
        await expert.waitForFunction(() => document.querySelector("tbody").getAttribute("aria-busy") === "false");
      }
    }
    await reviewRow.getByRole("button",{name:"审核",exact:true}).click();
    const reviewDialog = expert.getByRole("dialog");
    await reviewDialog.locator('[name="review_note"]').fill("已核对课程教学用途，同意在申请期限内使用。");
    await shot(expert,"06-expert-review");
    expert.once("dialog", confirmation => confirmation.accept());
    const approved = expert.waitForResponse(r => r.url().endsWith("/review") && r.request().method() === "POST");
    await reviewDialog.locator('button[value="approved"]').click();
    const license = await (await approved).json();
    assert.ok(license.license_no);

    const admin = await login("demo_admin01");
    await admin.goto("/ui/works/1");
    await admin.locator('[name="path"]').fill("grid.png");
    await admin.getByRole("button",{name:"登记文件"}).click();
    await admin.getByRole("button",{name:"核验完整性"}).click();
    await admin.getByText("指纹一致",{exact:true}).waitFor();
    await shot(admin,"12-media-check");
    await user.goto("/ui/licenses?work_id=1");
    await user.locator("tbody tr").filter({hasText:license.license_no}).getByRole("button",{name:"查看详情"}).click();
    await user.getByRole("link",{name:"查看完整证据链"}).waitFor();
    await shot(user,"07-license");
    await user.getByRole("link",{name:"查看完整证据链"}).click();
    await user.getByText("指纹一致",{exact:true}).waitFor();
    assert.equal(await user.locator("[data-timeline] li").count(),3);
    await user.getByText("未记录签发版本",{exact:true}).waitFor();
    await shot(user,"08-evidence");

    const query = "/api/search?" + new URLSearchParams({q:"榆影纸纹"});
    const before = await (await user.request.get(query)).json();
    assert.ok(!before.items.some(row => row.work_code === "WRK-920001"));
    await admin.goto("/ui/data");
    await admin.locator('input[type="file"]').setInputFiles(fixture);
    await admin.getByRole("button",{name:"校验并导入"}).click();
    await admin.getByText(/写入 6 行。/).waitFor();
    const invalid = JSON.parse(fs.readFileSync(fixture,"utf8"));
    invalid.regions[0].region_code = "RGN-920002";
    invalid.projects[0].region_code = "RGN-920002";
    invalid.projects[0].project_code = "PRJ-920002";
    invalid.projects[0].techniques[0].technique_code = "TEC-920002";
    invalid.projects[0].sources[0].external_id = "WEB-920002";
    invalid.memberships[0].project_code = "PRJ-920002";
    invalid.works[0].project_code = "PRJ-920002";
    invalid.works[0].work_code = "WRK-920002";
    invalid.works[0].inheritor_code = "IHR-999999";
    await admin.locator('input[type="file"]').setInputFiles({name:"catalog-invalid.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(invalid))});
    await admin.getByRole("button",{name:"校验并导入"}).click();
    await admin.locator("[data-batches]").getByText(/works\[0\]/).waitFor();
    await shot(admin,"09-data-quality");
    await admin.locator("[data-batches]").getByText(/已接收/).waitFor();
    const drafts = await (await admin.request.get("/api/search?q=WRK-920001")).json();
    const draft = drafts.items[0];
    const context = await (await admin.request.get("/api/works/" + draft.work_id + "/context")).json();
    assert.equal(context.work.archive_status,"draft");
    const publicDraft = await (await user.request.get("/api/search?q=WRK-920001")).json();
    assert.equal(publicDraft.items.length,0);
    await admin.goto("/ui/works/" + draft.work_id);
    await admin.getByText("课程样本组 · WEB-920001").waitFor();
    await shot(admin,"11-resource-detail");
    await admin.getByRole("button",{name:"发布档案"}).click();
    await admin.getByText("档案已发布，可在智能检索中查询。").waitFor();
    const after = await (await user.request.get(query)).json();
    assert.notEqual(before.index_version,after.index_version);
    assert.equal(after.items[0].work_code,"WRK-920001");
    await user.goto("/ui/search");
    await user.locator('[name="q"]').fill("榆影纸纹");
    await user.getByRole("button",{name:"检索作品"}).click();
    await user.locator(".result-card").first().getByText("WRK-920001").waitFor();
    await shot(user,"10-import-search");
    assert.deepEqual(failures,[]);
    console.log(JSON.stringify({scenarios:3,application:request.application_no,license:license.license_no,
      imported:after.items[0].work_code,file:"matched",index_updated:true,screenshots:target ? 12 : 0}));
  } finally {
    try { if (browser) await browser.close(); }
    finally {
      server.kill();
      if (server.exitCode === null && server.signalCode === null && server.pid) await once(server, "exit");
      const resolved = fs.realpathSync(root);
      if (path.dirname(resolved) === fs.realpathSync(os.tmpdir()) && path.basename(resolved).startsWith("heritage-browser-")) {
        fs.rmSync(resolved,{recursive:true,force:true});
      }
    }
  }
}
main().catch(error => {console.error(error);process.exitCode=1;});
