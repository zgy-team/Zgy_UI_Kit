# -*- coding: utf-8 -*-
import hashlib,io,json,os
from pathlib import Path
import stat,tempfile,unittest,zipfile
import ssl
from unittest.mock import patch
from urllib.error import HTTPError
from zgy_ui import update as u, __version__ as SOURCE_VERSION
PROJECT=Path(__file__).resolve().parents[1]


def fixture(version="1.6.0", extra=None, change=None):
    buf=io.BytesIO()
    raw_names=[]
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        for p in (PROJECT/"zgy_ui").rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts:
                data=p.read_bytes()
                if p==PROJECT/"zgy_ui"/"__init__.py":data=data.replace(SOURCE_VERSION.encode(),version.encode())
                if change and p.name==change[0]:data=change[1]
                z.writestr("zgy_ui/"+p.relative_to(PROJECT/"zgy_ui").as_posix(),data)
        if extra:
            for name,data in extra:
                # Windows zipfile normalizes backslashes before writing.
                # Write an equal-length harmless marker, then replace its
                # bytes in the local and central headers (outside file data).
                if isinstance(name,str) and chr(92) in name:
                    marker=name.replace(chr(92),"~")
                    raw_names.append((marker.encode("ascii"),name.encode("ascii")))
                    z.writestr(marker,data)
                else:
                    z.writestr(name,data)
    raw=buf.getvalue()
    for marker,original in raw_names:
        assert len(marker)==len(original) and raw.count(marker)==2
        raw=raw.replace(marker,original)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert original.decode("ascii") in [info.orig_filename for info in z.infolist()]
    m=dict(schema=1,api=1,version=version,archive="zgy_ui-"+version+".zip",
           sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),commit="a"*40,
           python_min="3.8",qt=["PySide2","PySide6"])
    return raw,m


def release_fixture(raw,m):
    tag="v"+m["version"]
    prefix="https://github.com/"+u.REPO+"/releases/download/"+tag+"/"
    metadata=json.dumps(m).encode()
    release=dict(tag_name=tag,body="changelog",draft=False,prerelease=False,
        assets=[dict(name="zgy-ui-manifest.json",size=len(metadata),browser_download_url=prefix+"zgy-ui-manifest.json"),
                dict(name=m["archive"],size=len(raw),browser_download_url=prefix+m["archive"])])
    return release,metadata,prefix


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=u.Store(Path(self.tmp.name)/".ui-kit-cache","PySide2")
        self.raw,self.m=fixture()
        self.candidate={"manifest":self.m,"tag":"v1.6.0","notes":""}

    def test_check_release_explicit_public_api_only(self):
        release,meta,prefix=release_fixture(self.raw,self.m)
        calls=[]
        def getter(url,limit):
            calls.append(url)
            return {u.API:json.dumps(release).encode(),prefix+"zgy-ui-manifest.json":meta}[url]
        result=u.check_release("PySide2",getter)
        self.assertEqual(result["manifest"],self.m)
        self.assertEqual(calls,[u.API,prefix+"zgy-ui-manifest.json"])
        self.assertFalse(self.store.root.exists())

    def test_check_release_ignores_sibling_web_packages(self):
        release,meta,prefix=release_fixture(self.raw,self.m)
        release["assets"].extend([
            dict(name="zgy-ui-tokens-"+self.m["version"]+".tgz",size=4096,browser_download_url=prefix+"zgy-ui-tokens-"+self.m["version"]+".tgz"),
            dict(name="zgy-ui-vue-"+self.m["version"]+".tgz",size=65536,browser_download_url=prefix+"zgy-ui-vue-"+self.m["version"]+".tgz"),
            dict(name="zgy-ui-web-manifest.json",size=512,browser_download_url=prefix+"zgy-ui-web-manifest.json"),
        ])
        def getter(url,limit):
            return {u.API:json.dumps(release).encode(),prefix+"zgy-ui-manifest.json":meta}[url]
        self.assertEqual(u.check_release("PySide2",getter)["manifest"],self.m)

    def test_verify_release_assets_script(self):
        from tools import verify_release_assets
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            commit = "b" * 40
            py_bytes = b"py-zip-payload"
            tok_bytes = b"tokens-tgz-payload"
            vue_bytes = b"vue-tgz-payload"
            (out / "zgy_ui-1.17.0.zip").write_bytes(py_bytes)
            (out / "zgy-ui-tokens-1.17.0.tgz").write_bytes(tok_bytes)
            (out / "zgy-ui-vue-1.17.0.tgz").write_bytes(vue_bytes)
            (out / "zgy-ui-manifest.json").write_text(json.dumps({
                "schema": 1, "version": "1.17.0", "commit": commit,
                "archive": "zgy_ui-1.17.0.zip", "size": len(py_bytes),
                "sha256": hashlib.sha256(py_bytes).hexdigest(),
            }), encoding="utf-8")
            (out / "zgy-ui-web-manifest.json").write_text(json.dumps({
                "schema": 1, "version": "1.17.0", "commit": commit,
                "packages": {
                    "@zgy-ui/tokens": {"archive": "zgy-ui-tokens-1.17.0.tgz", "size": len(tok_bytes), "sha256": hashlib.sha256(tok_bytes).hexdigest()},
                    "@zgy-ui/vue": {"archive": "zgy-ui-vue-1.17.0.tgz", "size": len(vue_bytes), "sha256": hashlib.sha256(vue_bytes).hexdigest()},
                },
            }), encoding="utf-8")
            res = verify_release_assets.verify_dir(out)
            self.assertEqual(res["version"], "1.17.0")
            self.assertEqual(len(res["verified"]), 3)
            (out / "zgy-ui-vue-1.17.0.tgz").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "integrity mismatch"):
                verify_release_assets.verify_dir(out)

    def test_release_digest_when_available_must_match(self):
        release,meta,prefix=release_fixture(self.raw,self.m)
        release["assets"][0]["digest"]="sha256:"+hashlib.sha256(meta).hexdigest()
        release["assets"][1]["digest"]="sha256:"+self.m["sha256"]
        getter=lambda url,_:json.dumps(release).encode() if url==u.API else meta
        self.assertEqual(u.check_release("PySide2",getter)["manifest"],self.m)
        release["assets"][1]["digest"]="sha256:"+"0"*64
        with self.assertRaisesRegex(ValueError,"摘要"):u.check_release("PySide2",getter)
        release["assets"][0]["digest"]="sha256:"+"0"*64
        with self.assertRaisesRegex(ValueError,"摘要"):u.check_release("PySide2",getter)

    def test_malicious_asset_url_rejected_before_fetch(self):
        release,meta,prefix=release_fixture(self.raw,self.m)
        release["assets"][0]["browser_download_url"]="https://evil.example/manifest"
        with self.assertRaises(ValueError):u.check_release("PySide2",lambda *_:json.dumps(release).encode())

    def test_release_mismatch_draft_and_pre(self):
        for field,value in [("tag_name","v1.1.0"),("draft",True),("prerelease",True)]:
            r,_,_=release_fixture(self.raw,self.m);r[field]=value
            with self.assertRaises(ValueError):u.check_release("PySide2",lambda *_:json.dumps(r).encode())

    def test_manifest_compatibility_matrix(self):
        for change in [{"version":"1.1.0"},{"version":"2.0.0"},{"api":True},{"api":2},{"size":True},
                       {"size":u.MAX_ARCHIVE+1},{"qt":["Other"]},{"python_min":"3.99"},{"commit":"short"},
                       {"sha256":"../path"},{"archive":"../../bad.zip"},{"schema":2}]:
            with self.subTest(change=change),self.assertRaises(ValueError):u.manifest(dict(self.m,**change),"PySide2")

    def test_cache_atomic_stage_then_activate_rollback(self):
        self.assertIsNone(self.store.selected())
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        self.assertIsNone(self.store.selected())
        self.store.activate(ident);self.assertTrue(self.store.selected().is_dir())
        raw,m=fixture("1.7.0")
        other=self.store.stage({"manifest":m,"tag":"v1.7.0"},lambda *_:raw)
        self.store.activate(other)
        with self.assertRaises(ValueError):self.store.activate(ident)
        self.store.rollback();self.assertEqual(self.store.pointer()["active"],ident)
        self.store.rollback(True);self.assertIsNone(self.store.selected())
        self.assertEqual(set(Path(self.tmp.name).iterdir()),{self.store.root})

    def test_hash_wrong_cannot_activate_or_create_cache(self):
        with self.assertRaises(ValueError):self.store.stage(self.candidate,lambda *_:self.raw+b"x")
        self.assertFalse(self.store.root.exists())

    def test_traversal_case_collision_and_non_package(self):
        for name in ("zgy_ui/../x.py","zgy_ui\\evil.py","other/a.py","/zgy_ui/x.py","zgy_ui/C:foo.py","zgy_ui/CON.py","zgy_ui/Theme.py","zgy_ui/evil.exe"):
            raw,m=fixture(extra=[(name,b"x")])
            with self.subTest(name=name),self.assertRaises(ValueError):u.archive_files(raw,m)

    def test_symlink_zip_and_interface_validation(self):
        info=zipfile.ZipInfo("zgy_ui/link.py");info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        for raw,m in (fixture(extra=[(info,b"../victim")]),fixture(change=("theme.py",b"x=1")),fixture(change=("__init__.py",b'__version__="1.9.0"'))):
            with self.assertRaises(ValueError):u.archive_files(raw,m)

    def test_preflight_never_executes_code(self):
        raw,m=fixture(change=("__init__.py",b'__version__="1.6.0"\nraise RuntimeError("not executable in check")\n'))
        ident=self.store.stage({"manifest":m,"tag":"v1.6.0"},lambda *_:raw)
        self.assertIsNotNone(self.store.validate(ident))

    def test_cache_tampering_and_builtin_recovery(self):
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        self.store.activate(ident);pkg=self.store.selected()
        (pkg/"theme.py").write_bytes(b"x")
        with self.assertRaises(ValueError):self.store.selected()
        self.store.rollback(True);self.assertIsNone(self.store.selected())
        (self.store.root/"activation.json").write_text("broken",encoding="utf-8")
        self.store.rollback(True);self.assertIsNone(self.store.selected())

    def test_cache_symlink_rejected(self):
        other=Path(self.tmp.name)/"outside";other.mkdir()
        try:self.store.root.symlink_to(other,target_is_directory=True)
        except (OSError,NotImplementedError):self.skipTest("symlink unavailable")
        with self.assertRaises(ValueError):self.store.stage(self.candidate,lambda *_:self.raw)
        self.assertEqual(list(other.iterdir()),[])

    def test_rate_limit_reports_retry_and_keeps_offline(self):
        err=HTTPError(u.API,403,"rate limit",{"X-RateLimit-Remaining":"0","Retry-After":"60"},None)
        with patch("urllib.request.build_opener") as build:
            build.return_value.open.side_effect=err
            with self.assertRaisesRegex(RuntimeError,"60 秒后"):
                u.fetch(u.API,u.MAX_JSON)
        self.assertFalse(self.store.root.exists())

    def test_fallback_only_when_first_api_lookup_transient(self):
        raw,m=fixture()
        calls=[]
        def api(url,limit):
            calls.append(url)
            raise u.ReleaseUnavailable("rate limited")
        def latest():
            calls.append(u.LATEST_MANIFEST)
            return json.dumps(m).encode(),"v"+m["version"]
        candidate=u.check_release("PySide2",api,latest)
        self.assertEqual(candidate["source"],"manifest")
        self.assertIn("API 资产摘要暂不可用",candidate["notes"])
        self.assertEqual(calls,[u.API,u.LATEST_MANIFEST])
        staged=self.store.stage(candidate,lambda url,_:(self.assertEqual(url,"https://github.com/"+u.REPO+"/releases/download/v1.6.0/"+m["archive"]),raw)[1])
        self.assertTrue(self.store.validate(staged).is_dir())
        self.assertIsNone(self.store.selected())

    def test_nontransient_and_security_errors_never_fallback(self):
        raw,m=fixture()
        release,meta,prefix=release_fixture(raw,m)
        def alternate():self.fail("unexpected fallback")
        for code in (401,403,404):
            with patch("urllib.request.build_opener") as build:
                build.return_value.open.side_effect=HTTPError(u.API,code,"error",{},None)
                with self.assertRaises(RuntimeError) as result:u.check_release("PySide2",latest_getter=alternate)
                self.assertNotIsInstance(result.exception,u.ReleaseUnavailable)
        with patch("urllib.request.build_opener") as build:
            from urllib.error import URLError
            build.return_value.open.side_effect=URLError(ssl.SSLCertVerificationError("certificate fail"))
            with self.assertRaisesRegex(RuntimeError,"TLS"):u.check_release("PySide2",latest_getter=alternate)
        def manifest_failed(url,_):
            if url==u.API:return json.dumps(release).encode()
            raise u.ReleaseUnavailable("manifest unavailable")
        with self.assertRaises(u.ReleaseUnavailable):u.check_release("PySide2",manifest_failed,alternate)
        with self.assertRaises(ValueError):u.check_release("PySide2",lambda *_:b"bad JSON",alternate)

    def test_fallback_http_transient_classification(self):
        for code,headers in [(429,{}),(403,{"X-RateLimit-Remaining":"0"}),(503,{})]:
            with patch("urllib.request.build_opener") as build:
                build.return_value.open.side_effect=HTTPError(u.API,code,"temporary",headers,None)
                with self.assertRaises(u.ReleaseUnavailable):u.fetch(u.API,u.MAX_JSON)
        with patch("urllib.request.build_opener") as build:
            build.return_value.open.side_effect=ConnectionResetError("reset")
            with self.assertRaises(u.ReleaseUnavailable):u.fetch(u.API,u.MAX_JSON)

    def test_fallback_redirect_must_pin_exact_repo_tag_before_cdn(self):
        prefix="https://github.com/"+u.REPO+"/releases/download/"
        exact=prefix+"v1.6.0/zgy-ui-manifest.json"
        cdn="https://release-assets.githubusercontent.com/file?sig=opaque"
        for bad in ("https://release-assets.githubusercontent.com/file",prefix+"v2.0.0/zgy-ui-manifest.json",
                    prefix+"v1.6.0/anything.zip",prefix+"v1.6.0/zgy-ui-manifest.json?query",
                    "http://github.com/"+u.REPO+"/releases/download/v1.6.0/zgy-ui-manifest.json",
                    "https://github.com/evil/repo/releases/download/v1.6.0/zgy-ui-manifest.json"):
            self.assertFalse(u._LatestManifestRedirect().permit(u.LATEST_MANIFEST,bad))
        chain=u._LatestManifestRedirect()
        self.assertTrue(chain.permit(u.LATEST_MANIFEST,exact))
        self.assertEqual(chain.tag,"v1.6.0")
        self.assertTrue(chain.permit(exact,cdn))
        for bad in ("https://release-assets.githubusercontent.com.evil/file",
                    "http://release-assets.githubusercontent.com/file",
                    "https://user@release-assets.githubusercontent.com/file",
                    prefix+"v1.7.0/zgy-ui-manifest.json"):
            self.assertFalse(chain.permit(exact,bad))

    def test_fallback_wrong_version_incompatible_and_offline(self):
        raw,m=fixture()
        def api(*_):raise u.ReleaseUnavailable("API offline")
        for value,tag in [(m,"v1.7.0"),(dict(m,api=2),"v1.6.0"),(dict(m,sha256="bad"),"v1.6.0"),
                          (m,"v1.1.0"),(m,"v2.0.0")]:
            with self.subTest(tag=tag,value=value),self.assertRaisesRegex(RuntimeError,"备用清单"):
                u.check_release("PySide2",api,lambda:(json.dumps(value).encode(),tag))
        def offline():raise u.ReleaseUnavailable("CDN offline")
        with self.assertRaisesRegex(RuntimeError,"API offline.*备用清单|备用清单检查未完成"):
            u.check_release("PySide2",api,offline)
        self.assertFalse(self.store.root.exists())

    def test_url_allowlist(self):
        initial="https://github.com/"+u.REPO+"/releases/download/v1.6.0/zgy_ui-1.6.0.zip"
        for url in ("http://github.com/"+u.REPO+"/releases/download/v1.6.0/zgy_ui-1.6.0.zip",
                    "https://github.com/other/repo/releases/download/v1.6.0/zgy_ui-1.6.0.zip",
                    "https://release-assets.githubusercontent.com.evil.example/a","https://user@release-assets.githubusercontent.com/a"):
            self.assertFalse(u._url_allowed(url,initial))
        self.assertTrue(u._url_allowed(initial,initial))
        self.assertTrue(u._url_allowed("https://release-assets.githubusercontent.com/a?sig=123",initial))



    def test_pinned_release_and_commit_are_exact(self):
        release,meta,prefix=release_fixture(self.raw,self.m)
        calls=[]
        def get(url,_):
            calls.append(url)
            return {u.API_BASE+"/tags/v1.6.0":json.dumps(release).encode(),prefix+"zgy-ui-manifest.json":meta}[url]
        c=u.check_release(None,get,version="1.6.0",py="3.8",expected_commit="a"*40)
        self.assertEqual(c["manifest"],self.m)
        self.assertEqual(calls,[u.API_BASE+"/tags/v1.6.0",prefix+"zgy-ui-manifest.json"])
        with self.assertRaises(ValueError):u.check_release(None,get,version="1.6.0",py="3.8",expected_commit="b"*40)
        def limited(url,_):
            if url.endswith("/tags/v1.6.0"):raise u.ReleaseUnavailable("API limited")
            if url==prefix+"zgy-ui-manifest.json":return meta
            self.fail(url)
        self.assertEqual(u.check_release("PySide6",limited,version="1.6.0",expected_commit="a"*40)["source"],"manifest")
        with self.assertRaises(RuntimeError):u.check_release("PySide6",limited,version="1.6.0",expected_commit="b"*40)
        for invalid in ("main","1.6.0-beta","../x","2.0.0","1.06.0"):
            with self.assertRaises(ValueError):u.check_release(None,get,version=invalid)

    def test_target_python_binding_and_no_qt_startup(self):
        self.assertEqual(u.manifest(self.m,None,"3.8"),self.m)
        with self.assertRaises(ValueError):u.manifest(self.m,"PySide6","3.7")
        with self.assertRaises(ValueError):u.manifest(self.m,"PyQt6","3.13")
        with self.assertRaises(ValueError):u.Store(self.store.root,None)
        with patch.object(u,"detect_qt",return_value=None):
            self.assertEqual(u.startup_selection(self.store.root)["source"],"none")
            self.assertEqual(u.startup_selection(self.store.root,qt="PySide6")["source"],"none")
        with patch.object(u,"detect_qt",return_value="PySide2"):
            self.assertEqual(u.startup_selection(self.store.root,qt="PySide6")["source"],"none")
            out=u.startup_selection(self.store.root,PROJECT/"zgy_ui")
            self.assertEqual(out["source"],"bundled")
        self.assertFalse(self.store.root.exists())

    def test_reuse_verified_cache_offline_reject_manifest_commit_drift(self):
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        def no_network(*_):self.fail("offline cache must not fetch")
        self.assertEqual(self.store.stage(self.candidate,no_network),ident)
        with self.assertRaises(ValueError):
            self.store.stage(dict(self.candidate,manifest=dict(self.m,commit="b"*40)),no_network)
        self.store.activate(ident)
        with patch.object(u,"detect_qt",return_value="PySide2"):
            self.assertEqual(u.startup_selection(self.store.root,PROJECT/"zgy_ui")["source"],"cache")
            (self.store.selected()/"theme.py").write_text("modified",encoding="utf8")
            before=self.store.pointer()
            out=u.startup_selection(self.store.root,PROJECT/"zgy_ui")
            self.assertEqual(out["source"],"bundled")
            self.assertEqual(self.store.pointer(),before)

    def test_newer_current_no_implicit_downgrade_and_rewritten_release(self):
        store=u.Store(self.store.root,"PySide6",current_version="1.7.0")
        ident=store.stage(self.candidate,lambda *_:self.raw)
        with self.assertRaises(ValueError):store.activate(ident)
        self.assertIsNone(store.selected())
        self.store.activate(ident)
        raw,m=fixture(extra=[("zgy_ui/new.py",b"x=1")])
        other=self.store.stage({"manifest":m,"tag":"v1.6.0"},lambda *_:raw)
        with self.assertRaises(ValueError):self.store.activate(other)
        self.assertEqual(self.store.pointer()["active"],ident)
        self.assertEqual(u.installed_ver("1.4.2"),(1,4,2))
        self.assertEqual(u.installed_ver("2.0.0"),(2,0,0))

    def test_redirect_cannot_switch_to_api_or_another_asset(self):
        initial=u._tag_url("1.6.0","zgy_ui-1.6.0.zip")
        for bad in (u.API, u.API_BASE+"/tags/v1.6.0",u._tag_url("1.7.0","zgy_ui-1.7.0.zip"),
                    "https://@release-assets.githubusercontent.com/file","https://release-assets.githubusercontent.com:bad/file"):
            self.assertFalse(u._url_allowed(bad,initial),bad)
        self.assertFalse(u._url_allowed(u._tag_url("1.6.0","zgy-ui-manifest.json"),initial))
        self.assertFalse(u._url_allowed(u.API_BASE+"/tags/v1.6.0",u.API))
        self.assertFalse(u._url_allowed("https://release-assets.githubusercontent.com/file","https://release-assets.githubusercontent.com/file"))

    def test_pointer_lock_serializes_activations(self):
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        path=self.store.root/".activation.lock"
        with u._global_lock(path):
            with self.assertRaises(RuntimeError):self.store.activate(ident)
            self.assertIsNone(self.store.selected())
        self.store.activate(ident)
        self.assertEqual(self.store.pointer()["active"],ident)

    def test_import_only_check_never_loads_host_or_qt(self):
        import subprocess,sys
        code="import sys; tracked=lambda: {x for x in sys.modules if x.startswith(('maya','bpy','PySide','PyQt'))}; before=tracked(); from zgy_ui import update; assert tracked()==before; print('NO_DCC_QT_IMPORT')"
        env=dict(os.environ,PYTHONPATH=str(PROJECT),PYTHONDONTWRITEBYTECODE="1")
        r=subprocess.run([sys.executable,"-B","-c",code],cwd=str(PROJECT),env=env,text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("NO_DCC_QT_IMPORT",r.stdout)

    def test_target_python_ast_syntax_preflight(self):
        raw,m=fixture(extra=[("zgy_ui/modern.py",b"match value:\n    case 1: pass\n")])
        with self.assertRaises(SyntaxError):u.archive_files(raw,m,"3.8")
        import sys
        if sys.version_info>=(3,10):
            self.assertIn("modern.py",u.archive_files(raw,m,"3.10"))

    def test_offline_discovery_reports_tampered_staged_versions(self):
        self.assertEqual(self.store.staged(),[])
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        self.assertTrue(self.store.staged()[0]["valid"])
        (self.store.validate(ident)/"theme.py").write_text("changed",encoding="utf8")
        row=self.store.staged()[0]
        self.assertFalse(row["valid"]);self.assertEqual(row["identity"],ident)
        self.assertIsNone(self.store.selected())

    def test_prepare_startup_two_processes_never_write_bytecode(self):
        import subprocess,sys
        ident=self.store.stage(self.candidate,lambda *_:self.raw)
        self.store.activate(ident)
        bootstrap=PROJECT/"zgy_ui"/"update.py"
        code="""import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("kit_bootstrap",sys.argv[1])
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
u.detect_qt=lambda:"PySide2"
selection=u.prepare_startup(sys.argv[2]);assert selection["source"]=="cache"
sys.path.insert(0,str(Path(selection["package"]).parent))
import zgy_ui
assert zgy_ui.__version__=="1.6.0"
print("SAFE_BOOTSTRAP")
"""
        env=dict(os.environ,PYTHONPATH=str(PROJECT))
        env.pop("PYTHONDONTWRITEBYTECODE",None)
        for _ in range(2):
            r=subprocess.run([sys.executable,"-B","-c",code,str(bootstrap),str(self.store.root)],cwd=str(PROJECT),env=env,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("SAFE_BOOTSTRAP",r.stdout)
            self.assertEqual(self.store.validate(ident),self.store.selected())
        # A caller forgetting -B is rejected, not silently changing sys settings.
        r=subprocess.run([sys.executable,"-c",code.replace("selection=u.prepare_startup","sys.dont_write_bytecode=False\nselection=u.prepare_startup"),str(bootstrap),str(self.store.root)],cwd=str(PROJECT),env=env,text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0);self.assertIn("PYTHONDONTWRITEBYTECODE",r.stderr)
        with self.assertRaisesRegex(RuntimeError,"already imported"):
            u.prepare_startup(self.store.root)

    def test_binding_probe_mirror_and_no_updater_runtime_dependency(self):
        import ast,subprocess,sys
        def definition(path):
            tree=ast.parse(path.read_text(encoding="utf8"))
            return next(ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="detect_qt")
        self.assertEqual(definition(PROJECT/"zgy_ui/update.py"),definition(PROJECT/"zgy_ui/_qt_binding.py"))
        code="""import types,sys
for key in tuple(sys.modules):
    if key.startswith(("PySide2","PySide6","PyQt5","PyQt6")):sys.modules.pop(key)
binding=types.ModuleType("PySide6");binding.__path__=[]
for name in ("QtCore","QtGui","QtWidgets"):setattr(binding,name,types.ModuleType("PySide6."+name))
sys.modules["PySide6"]=binding
from zgy_ui import qt
assert qt._BINDING=="PySide6" and "zgy_ui.update" not in sys.modules
"""
        env=dict(os.environ,PYTHONPATH=str(PROJECT),PYTHONDONTWRITEBYTECODE="1")
        run=subprocess.run([sys.executable,"-B","-c",code],cwd=str(PROJECT),env=env,text=True,capture_output=True)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_binding_partial_loaded_and_mixed_policy_isolated(self):
        import subprocess,sys
        code="""import importlib.util,sys,types
from zgy_ui import update as u
scenario=sys.argv[1]
# Dedicated Python children, not the live DCC UI.
for name in tuple(sys.modules):
    if name.startswith(("PySide2","PySide6","PyQt5","PyQt6")):sys.modules.pop(name)
def loaded(name):
    module=types.ModuleType(name);module.__path__=[];sys.modules[name]=module
    for part in ("QtCore","QtGui","QtWidgets"):
        obj=types.ModuleType(name+"."+part);setattr(module,part,obj)
        if part=="QtCore":sys.modules[name+"."+part]=obj
if scenario=="partial":
    loaded("PySide6")
    # Even if Qt5 is installed, loaded QtCore from Qt6 is authoritative.
    u.importlib.util.find_spec=lambda name:object()
    from zgy_ui import qt
    assert qt._BINDING=="PySide6" and not any(k.startswith("PySide2") for k in sys.modules)
elif scenario=="mixed":
    loaded("PySide6");loaded("PySide2")
    assert u.detect_qt() is None
    try:from zgy_ui import qt
    except ImportError:pass
    else:raise AssertionError("mixed Qt must fail")
elif scenario=="pyqt":
    loaded("PyQt6")
    assert u.detect_qt() is None
    try:from zgy_ui import qt
    except ImportError:pass
    else:raise AssertionError("PyQt host must fail")
else:
    u.importlib.util.find_spec=lambda name:object()
    assert u.detect_qt()=="PySide2"
print("BINDING_POLICY_OK")
"""
        env=dict(os.environ,PYTHONPATH=str(PROJECT),PYTHONDONTWRITEBYTECODE="1")
        for scenario in ("partial","mixed","pyqt","default"):
            r=subprocess.run([sys.executable,"-B","-c",code,scenario],cwd=str(PROJECT),env=env,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("BINDING_POLICY_OK",r.stdout)


    def test_verify_release_assets_rejects_traversal_and_invalid_manifest_fields(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("verify_release_assets", PROJECT / "tools" / "verify_release_assets.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        readme = PROJECT / "README.md"
        raw = readme.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        size = len(raw)

        # Case 1: path traversal archive pointing outside release_dir
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "zgy-ui-manifest.json").write_text(json.dumps({
                "schema": 1, "version": "1.19.1", "commit": "a" * 40,
                "archive": str(readme.resolve()), "size": size, "sha256": sha,
            }), encoding="utf-8")
            (td / "zgy-ui-web-manifest.json").write_text(json.dumps({
                "schema": 1, "version": "1.19.1", "commit": "a" * 40,
                "packages": {
                    "@zgy-ui/tokens": {"archive": str(readme.resolve()), "size": size, "sha256": sha},
                    "@zgy-ui/vue": {"archive": str(readme.resolve()), "size": size, "sha256": sha},
                },
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                mod.verify_dir(td)

        # Case 2: null version/commit, missing schema, uppercase sha256, bool size
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            dummy = td / "zgy_ui-1.19.1.zip"
            dummy.write_bytes(b"x")
            (td / "zgy-ui-manifest.json").write_text(json.dumps({
                "version": None, "commit": None,
                "archive": dummy.name, "size": True, "sha256": hashlib.sha256(b"x").hexdigest().upper(),
            }), encoding="utf-8")
            (td / "zgy-ui-web-manifest.json").write_text(json.dumps({
                "version": None, "commit": None,
                "packages": {
                    "@zgy-ui/tokens": {"archive": dummy.name, "size": True, "sha256": hashlib.sha256(b"x").hexdigest().upper()},
                    "@zgy-ui/vue": {"archive": dummy.name, "size": True, "sha256": hashlib.sha256(b"x").hexdigest().upper()},
                },
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                mod.verify_dir(td)


if __name__=="__main__":unittest.main()
