import contextlib
import base64
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"llama-service"
loader=importlib.machinery.SourceFileLoader("llama_service",str(SOURCE))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec); loader.exec_module(m)


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        app=self.root/"Library"/"Application Support"/"llama-service"
        names=dict(HOME=self.root,ROOT=app,PLIST=self.root/"Library"/"LaunchAgents"/"local.llama-server.plist",
                   DEST=self.root/".local"/"bin"/"llama-service",LOGS=app/"logs",MODELS=app/"models",
                   CONFIG=app/"config.json",PREVIOUS=app/"previous.json",INDEX=app/"models.json",
                   HISTORY=app/"benchmarks.jsonl")
        self.patchers=[]
        for k,v in names.items(): self.mock(k,v)
        self.binary=self.root/"Cellar"/"llama.cpp"/"1.2.0"/"bin"/"llama-server"
        self.binary.parent.mkdir(parents=True)
        self.binary.write_text("fake executable")
        self.binary.chmod(0o755)
        self.active=False
        self.disabled=False
        self.fail_reload=False
        self.busy=False
        self.fail_brew=False
        self.calls=[]
        self.mock("guard",lambda:None)
        self.mock("brew",lambda:"brew")
        self.mock("brew_binary",lambda:self.binary)
        self.mock("run",self.fake_run)
        self.mock("port_free",lambda port:True)
        self.mock("api",self.fake_api)
        self.mock("wait_health",self.fake_wait_health)
        self.mock("download_model",self.fake_download)
        self.mock("memory_rss",lambda:128.0)
        self.mock("confirm",lambda prompt:True)

    def mock(self,name,value):
        p=patch.object(m,name,value)
        p.start(); self.addCleanup(p.stop)

    def fake_run(self,*cmd,check=True,capture=True,env=None):
        cmd=tuple(map(str,cmd)); self.calls.append(cmd)
        def res(code=0,stdout="",stderr=""):
            if code and check: raise m.Error("mock failed: "+str(cmd))
            return subprocess.CompletedProcess(cmd,code,stdout,stderr)
        if cmd[0]=="launchctl":
            op=cmd[1]
            if op=="print": return res(0,"state = running\npid = 1\n") if self.active else res(1)
            if op=="print-disabled": return res(0,'{\n  "'+m.LABEL+'" => '+('disabled' if self.disabled else 'enabled')+'\n}')
            if op=="bootstrap":
                if self.disabled: return res(1,stderr="disabled override")
                if not Path(cmd[3]).is_file(): return res(1,stderr="missing plist")
                self.active=True; return res()
            if op=="bootout":
                self.active=False; return res()
            if op=="enable": self.disabled=False; return res()
            if op=="disable": self.disabled=True; return res()
        if cmd[0]=="brew":
            if cmd[1]=="list": return res(0,"llama.cpp 1.2.0\n")
            if cmd[1]=="outdated": return res(0,'{"formulae":[]}')
            if cmd[1] in ("update","upgrade"): return res(1 if self.fail_brew else 0)
            if cmd[1]=="--cellar": return res(0,str(self.root/"Cellar"/"llama.cpp"))
            if cmd[1]=="install": return res()
        if cmd[1:]==("--version",): return res(0,"build: test")
        if cmd[1:]==("--help",): return res(0,"--sleep-idle-seconds SECONDS")
        if cmd[1:]==("--list-devices",): return res(0,"Metal")
        if cmd[0]=="sysctl": return res(0,"MacBookAir10,1" if cmd[-1]=="hw.model" else "8589934592")
        raise AssertionError(cmd)

    def fake_download(self,identifier):
        m.safe_model_id(identifier)
        data=b"GGUF"+identifier.encode()
        sha=hashlib.sha256(data).hexdigest()
        m.MODELS.mkdir(parents=True,exist_ok=True)
        (m.MODELS/(sha+".gguf")).write_bytes(data)
        index=m.installed_index()
        index[identifier]={"sha256":sha,"size":len(data),"filename":"mock.gguf","revision":"a"*40}
        m.atomic_json(m.INDEX,index)

    def fake_api(self,cfg,path,data=None,timeout=10):
        if path=="/health": return {"status":"ok" if self.active else "loading"}
        if path=="/props": return {"sleeping":False}
        if path=="/v1/models": return {"data":[{"id":cfg["alias"]}]}
        if path.startswith("/slots"): return [{"is_processing":self.busy}]
        if path=="/tokenize": return {"tokens":list(range(5000))}
        if path=="/completion":
            return {"timings":{"cache_n":0,"prompt_n":len(data["prompt"]),
                "predicted_n":data["n_predict"],"prompt_per_second":100,
                "predicted_per_second":10,"prompt_ms":10000,"predicted_ms":6400}}
        raise AssertionError(path)

    def fake_wait_health(self,cfg,seconds=120):
        if self.fail_reload:
            self.fail_reload=False
            raise m.Error("mock load failure")
        if not self.active: raise m.Error("mock not active")

    def cli(self,*args,error=None):
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()):
            if error:
                with self.assertRaisesRegex(m.Error,error):
                    m.main(list(args))
            else:
                self.assertEqual(m.main(list(args)),0)
        return stdout.getvalue()

    def install(self):
        self.cli("--install",m.DEFAULT["model"])

    def test_install_config_plist(self):
        self.install()
        self.assertEqual(m.settings(),m.DEFAULT)
        self.assertTrue(m.DEST.exists())
        self.assertTrue(self.active)
        plist=plistlib.loads(m.PLIST.read_bytes())
        self.assertTrue(m.verify_owned(m.PLIST.read_bytes()))
        self.assertEqual(plist["Label"],m.LABEL)
        self.assertIn("--sleep-idle-seconds",plist["ProgramArguments"])
        self.assertEqual(plist["ProgramArguments"][plist["ProgramArguments"].index("--host")+1],"127.0.0.1")
        self.assertEqual(json.loads(self.cli("--status","--json"))["model"],m.DEFAULT["model"])
        self.cli("--install")
        self.assertEqual(m.settings(),m.DEFAULT)

    def test_model_switch_rollback_and_busy(self):
        self.install()
        original=m.settings()
        second=m.PRESETS["MiniCPM5 2B"]
        self.busy=True
        self.cli("--set-model",second,error="busy")
        self.assertEqual(m.settings(),original)
        self.busy=False
        self.cli("--set-model",second)
        self.assertEqual(m.settings()["model"],second)
        self.assertTrue(self.active)
        self.assertEqual(m.settings()["alias"],original["alias"])
        self.cli("--rollback")
        self.assertEqual(m.settings(),original)
        self.assertTrue(self.active)
        self.fail_reload=True
        self.cli("--set-model",second,error="prior configuration restored")
        self.assertEqual(m.settings(),original)
        self.assertTrue(self.active)

    def test_stop_and_config_preserve(self):
        self.install()
        self.cli("--stop")
        self.assertFalse(self.active)
        self.assertFalse(self.disabled)
        self.assertTrue(m.PLIST.exists())
        self.cli("--set-params","context=8192")
        self.assertFalse(self.active)
        self.assertEqual(m.settings()["context"],8192)
        self.cli("--set-profile","fast")
        self.assertEqual(m.settings()["context"],2048)
        self.cli("--set-params","idle_seconds=-1")
        self.assertNotIn("--sleep-idle-seconds",plistlib.loads(m.PLIST.read_bytes())["ProgramArguments"])
        self.cli("--start")
        self.assertTrue(self.active)
        self.cli("--restart")
        self.assertTrue(self.active)

    def test_invalid_and_dry_run(self):
        self.install()
        original=m.CONFIG.read_bytes()
        self.cli("--set-params","context=99999",error="Invalid context")
        self.cli("--set-model","https://example.com:Q4_K_M",error="Use OWNER")
        result=json.loads(self.cli("--set-params","context=8192","--dry-run","--json"))
        self.assertTrue(result["dry_run"])
        self.assertEqual(original,m.CONFIG.read_bytes())
        self.cli("--set-params","ubatch=512","batch=128",error="ubatch")
        self.assertEqual(original,m.CONFIG.read_bytes())

    def test_benchmark_history_and_compare(self):
        self.install()
        self.cli("--test","--prompt","1024","--generate","64","--json")
        result=json.loads(self.cli("--test","--prompt","1024","--generate","64","--json"))
        self.assertEqual(result["timings"]["prompt_n"],1024)
        self.assertEqual(result["comparison"]["prompt_per_second_percent"],0)
        self.assertEqual(len(m.HISTORY.read_text().splitlines()),2)
        self.cli("--test","--prompt","4096",error="exceed context")

    def test_download_list_remove_and_uninstall(self):
        self.install()
        other=m.PRESETS["Qwen3.5 2B"]
        self.cli("--download-model",other)
        self.assertEqual(m.settings()["model"],m.DEFAULT["model"])
        self.assertIn(other,m.installed_index())
        self.cli("--remove-model",m.DEFAULT["model"],error="active model")
        self.cli("--remove-model",other)
        self.assertNotIn(other,m.installed_index())
        # Cancellation must preserve every managed file.
        with patch.object(m,"confirm",lambda _:False): self.cli("--uninstall")
        self.assertTrue(m.CONFIG.exists())
        self.cli("--uninstall")
        self.assertFalse(m.ROOT.exists())
        self.assertFalse(m.PLIST.exists())
        self.assertFalse(m.DEST.exists())
        self.assertTrue(self.binary.exists())

    def test_update_failure_and_stopped_state(self):
        self.install()
        self.cli("--update")
        self.assertTrue(self.active)
        self.fail_brew=True
        self.cli("--update",error="previous service configuration restored")
        self.assertTrue(self.active)
        self.fail_brew=False
        self.cli("--stop")
        self.cli("--update")
        self.assertFalse(self.active)

    def test_export_import(self):
        self.install()
        dest=self.root/"settings.json"
        self.cli("--export-config",str(dest))
        self.cli("--set-params","context=8192")
        self.cli("--import-config",str(dest))
        self.assertEqual(m.settings()["context"],4096)
        self.cli("--export-config",str(dest),error="Destination exists")

    def test_unmanaged_plist_not_overwritten(self):
        m.PLIST.parent.mkdir(parents=True)
        old=plistlib.dumps({"Label":m.LABEL,"ProgramArguments":["/bin/something","--other"]})
        m.PLIST.write_bytes(old)
        self.cli("--install",m.DEFAULT["model"],error="Existing LaunchAgent preserved")
        self.cli("--uninstall",error="Unmanaged")
        self.assertEqual(old,m.PLIST.read_bytes())

    def test_legacy_migration(self):
        m.PLIST.parent.mkdir(parents=True)
        old=plistlib.dumps({"Label":m.LABEL,"ProgramArguments":[str(self.binary),"-hf",m.DEFAULT["model"],"--alias","phi-4-mini","-c","4096","-ngl","99","-np","1","--host","127.0.0.1","--port","8080"]})
        m.PLIST.write_bytes(old)
        self.active=True
        self.cli("--migrate")
        self.assertTrue(self.active)
        self.assertEqual(m.settings()["alias"],"phi-4-mini")
        self.assertEqual((m.ROOT/"legacy.plist").read_bytes(),old)

    def test_checksum_download_failure(self):
        data=b"GGUFtest"
        real_download=ORIGINAL_DOWNLOAD
        identifier=m.DEFAULT["model"]
        expected=dict(filename="x-Q4_K_M.gguf",revision="a"*40,sha256="0"*64,size=len(data),url="https://huggingface.co/mock")
        with patch.object(m,"resolve_model",lambda _:expected),patch.object(m.urllib.request,"urlopen",lambda *args,**kw:io.BytesIO(data)):
            with self.assertRaisesRegex(m.Error,"checksum"):
                real_download(identifier)
        self.assertEqual(list(m.MODELS.glob("*.gguf")),[])

    def test_download_success_and_cached_file(self):
        data=b"GGUFverified"
        real_download=ORIGINAL_DOWNLOAD
        identifier=m.DEFAULT["model"]
        sha=hashlib.sha256(data).hexdigest()
        expected=dict(filename="x-Q4_K_M.gguf",revision="a"*40,sha256=sha,size=len(data),url="https://huggingface.co/mock")
        with patch.object(m,"resolve_model",lambda _:expected),patch.object(m.urllib.request,"urlopen",lambda *a,**kw:io.BytesIO(data)):
            real_download(identifier)
        self.assertEqual(m.model_path(identifier).read_bytes(),data)
        with patch.object(m,"resolve_model",side_effect=AssertionError("Cached file should not be fetched")):
            real_download(identifier)
        self.assertEqual(len(m.installed_index()),1)

    def test_smoke_failure_rolls_back(self):
        self.install()
        saved=m.settings()
        original=self.fake_api
        def api(cfg,path,data=None,timeout=10):
            if path=="/completion" and cfg["model"]!=saved["model"]:
                return {"timings":{"predicted_n":0}}
            return original(cfg,path,data,timeout)
        with patch.object(m,"api",api):
            self.cli("--set-model",m.PRESETS["MiniCPM5 2B"],error="prior configuration restored")
        self.assertEqual(m.settings(),saved)
        self.assertTrue(self.active)

    def test_dry_run_fresh_does_not_create_files(self):
        self.cli("--install","--dry-run")
        self.assertFalse(m.ROOT.exists())
        self.assertFalse(m.PLIST.exists())
        self.assertFalse(m.DEST.exists())

    def test_sleep_flag_capability_validation(self):
        self.install()
        old=m.CONFIG.read_bytes()
        old_run=self.fake_run
        def run(*cmd,**kw):
            if tuple(map(str,cmd[1:]))==("--help",):
                return subprocess.CompletedProcess(cmd,0,"no sleep option","")
            return old_run(*cmd,**kw)
        with patch.object(m,"run",run):
            self.cli("--set-params","context=8192",error="lacks idle sleep")
            self.assertEqual(m.CONFIG.read_bytes(),old)
            self.assertTrue(self.active)

    def test_doctor_status_fields(self):
        self.install()
        with patch.object(m.shutil,"which",return_value="/opt/homebrew/bin/brew"):
            out=json.loads(self.cli("--doctor","--json"))
        self.assertTrue(out["owned_agent"])
        self.assertEqual(out["hardware_memory_bytes"],8589934592)
        self.assertIn("Metal",out["metal_devices"])

    def test_runtime_and_login_are_independent_all_states(self):
        self.install()
        self.assertTrue(self.active)
        self.cli("--disable")
        self.assertTrue(self.active); self.assertFalse(m.PLIST.exists())
        self.assertTrue(m.agent_path().exists())
        self.assertFalse(json.loads(self.cli("--status","--json"))["login_startup"])
        self.cli("--stop")
        self.assertFalse(self.active); self.assertFalse(m.PLIST.exists())
        self.cli("--enable")
        self.assertFalse(self.active); self.assertTrue(m.PLIST.exists())
        self.cli("--start")
        self.assertTrue(self.active); self.assertTrue(m.PLIST.exists())
        self.cli("--disable")
        self.cli("--restart")
        self.assertTrue(self.active); self.assertFalse(m.PLIST.exists())
        self.cli("--stop")
        self.cli("--start")
        self.assertTrue(self.active); self.assertFalse(m.PLIST.exists())
        self.assertTrue(all(c[1]!="disable" for c in self.calls if c[0]=="launchctl"))

    def test_legacy_disabled_override_upgrade(self):
        self.install()
        m.agent_path().unlink()
        self.active=False; self.disabled=True
        self.cli("--install")
        self.assertFalse(m.agent_path().exists()) # installer refreshes script only
        self.assertFalse(json.loads(self.cli("--status","--json"))["login_startup"])
        self.cli("--start")
        self.assertTrue(self.active)
        self.assertFalse(self.disabled)
        self.assertTrue(m.agent_path().exists())
        self.assertFalse(m.PLIST.exists())
        self.cli("--stop")
        self.cli("--enable")
        self.assertTrue(m.PLIST.exists()); self.assertFalse(self.active)

    def test_configuration_and_update_preserve_disabled_login(self):
        self.install()
        self.cli("--disable")
        second=m.PRESETS["Qwen3.5 2B"]
        self.cli("--set-model",second); self.assertTrue(self.active)
        self.assertFalse(m.PLIST.exists())
        self.fail_reload=True
        self.cli("--set-params","context=8192",error="prior configuration restored")
        self.assertFalse(m.PLIST.exists()); self.assertTrue(self.active)
        self.cli("--update")
        self.assertTrue(self.active); self.assertFalse(m.PLIST.exists())
        self.fail_brew=True
        self.cli("--update",error="previous service configuration restored")
        self.assertTrue(self.active); self.assertFalse(m.PLIST.exists())

    def test_external_login_registration_not_overwritten(self):
        self.install()
        external=plistlib.dumps({"Label":m.LABEL,"ProgramArguments":["/bin/other"]})
        m.PLIST.write_bytes(external)
        self.cli("--disable",error="differ")
        self.assertEqual(m.PLIST.read_bytes(),external)
        self.assertTrue(self.active)

    def test_reset_params_keeps_model_alias_port_and_stop_disable(self):
        self.install()
        self.cli("--set-model",m.PRESETS["Qwen3.5 2B"])
        cfg=m.settings(); cfg["alias"]="personal-model"; m.apply_config(cfg)
        self.cli("--set-params","context=8192","threads=6","port=8088","idle_seconds=-1")
        self.cli("--disable"); self.cli("--stop")
        params=json.loads(self.cli("--get-params","--json"))
        self.assertEqual(params["threads"],6); self.assertNotIn("model",params)
        self.cli("--reset-params")
        reset=m.settings()
        self.assertEqual(reset["model"],cfg["model"])
        self.assertEqual(reset["alias"],"personal-model")
        self.assertEqual(reset["port"],8088)
        self.assertEqual(reset["context"],m.DEFAULT["context"])
        self.assertEqual(reset["threads"],m.DEFAULT["threads"])
        self.assertFalse(self.active); self.assertFalse(m.PLIST.exists())

    def test_mismatched_benchmark_no_comparison_and_bad_hash_refused(self):
        self.install()
        first=json.loads(self.cli("--test","--json"))
        self.assertIsNone(first["comparison"])
        self.assertEqual(first["backend"],"metal")
        self.cli("--set-params","gpu_layers=0")
        second=json.loads(self.cli("--test","--json"))
        self.assertEqual(second["backend"],"cpu"); self.assertIsNone(second["comparison"])
        file=m.model_path(m.settings()["model"])
        data=file.read_bytes(); file.write_bytes(data[:-1]+b"X")
        self.cli("--test",error="SHA-256")
        self.assertEqual(len(m.HISTORY.read_text().splitlines()),2)

    def test_mismatched_api_alias_refuses_benchmark(self):
        self.install()
        def api(cfg,path,data=None,timeout=10):
            return {"data":[{"id":"different"}]} if path=="/v1/models" else self.fake_api(cfg,path,data,timeout)
        with patch.object(m,"api",api): self.cli("--test",error="model alias differs")
        self.assertFalse(m.HISTORY.exists())

    def test_reported_props_path_mismatch_before_and_after(self):
        self.install()
        real_api=self.fake_api
        weight=m.model_path(m.settings()["model"])
        calls=[0]
        def api(cfg,path,data=None,timeout=10):
            if path=="/props":
                calls[0]+=1
                return {"sleeping":False,"model_path":str(weight if calls[0]<4 else weight.with_name("other.gguf"))}
            return real_api(cfg,path,data,timeout)
        with patch.object(m,"api",api):
            self.cli("--test",error="model path differs")
        self.assertFalse(m.HISTORY.exists())
        def bad_api(cfg,path,data=None,timeout=10):
            if path=="/props": return {"sleeping":False,"model_path":"/other/model.gguf"}
            return real_api(cfg,path,data,timeout)
        with patch.object(m,"api",bad_api):
            self.cli("--test",error="model path differs")
        self.assertFalse(m.HISTORY.exists())

    def test_weights_or_alias_changed_during_benchmark(self):
        self.install()
        weight=m.model_path(m.settings()["model"])
        real_api=self.fake_api
        def api(cfg,path,data=None,timeout=10):
            result=real_api(cfg,path,data,timeout)
            if path=="/completion" and data["n_predict"]==64:
                weight.write_bytes(weight.read_bytes()[:-1]+b"X")
            return result
        with patch.object(m,"api",api):
            self.cli("--test",error="changed during benchmark")
        self.assertFalse(m.HISTORY.exists())
        self.fake_download(m.settings()["model"])
        after=[False]
        def changed_alias(cfg,path,data=None,timeout=10):
            if path=="/v1/models" and after[0]: return {"data":[{"id":"different"}]}
            result=real_api(cfg,path,data,timeout)
            if path=="/completion" and data["n_predict"]==64: after[0]=True
            return result
        with patch.object(m,"api",changed_alias):
            self.cli("--test",error="model alias differs")
        self.assertFalse(m.HISTORY.exists())

    def test_history_size_bound(self):
        self.install()
        m.HISTORY.write_bytes(b"x"*(10*1024**2+1))
        self.cli("--test",error="too large")
        self.assertEqual(m.HISTORY.stat().st_size,10*1024**2+1)

    def test_legacy_active_disabled_override_migration_failure(self):
        m.PLIST.parent.mkdir(parents=True)
        old=plistlib.dumps({"Label":m.LABEL,"ProgramArguments":[str(self.binary),"-hf",m.DEFAULT["model"],"--port","8080"]})
        m.PLIST.write_bytes(old); self.active=True; self.disabled=True
        self.fail_reload=True
        self.cli("--migrate",error="original restored")
        self.assertTrue(self.active); self.assertTrue(self.disabled)
        self.assertEqual(m.PLIST.read_bytes(),old)
        self.assertFalse(m.agent_path().exists())
        self.assertFalse(m.CONFIG.exists())

    def test_symlink_launchagents_parent_refused(self):
        external=self.root/"external"
        external.mkdir()
        m.PLIST.parent.parent.mkdir(parents=True)
        m.PLIST.parent.symlink_to(external,target_is_directory=True)
        self.cli("--install",m.DEFAULT["model"],error="symbolic-link")
        self.assertEqual(list(external.iterdir()),[])
        self.assertFalse(m.CONFIG.exists())

    def test_history_bad_or_unverified_prior_ignored(self):
        self.install()
        first=json.loads(self.cli("--test","--json"))
        # v0.1.0 records lacked backend and verified model hashing at benchmark time.
        first.pop("benchmark_schema")
        first["timings"]["prompt_per_second"]=0
        m.HISTORY.write_text("not JSON\n"+json.dumps(first)+"\n")
        second=json.loads(self.cli("--test","--json"))
        self.assertIsNone(second["comparison"])
        third=json.loads(self.cli("--test","--json"))
        self.assertEqual(third["comparison"]["predicted_per_second_percent"],0)

    def test_self_update_atomically_replaces_only_installed_manager(self):
        self.install()
        current=m.DEST.read_bytes()
        raw=current.replace(b'VERSION = "0.3.0"',b'VERSION = "0.3.1"')
        # Even malicious top-level code must never run as part of syntax check.
        raw+=b'\nraise RuntimeError("do not execute during update")\n'
        digest=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        calls=[]
        def fetch(endpoint):
            calls.append(endpoint)
            if endpoint=="commits/main": return {"sha":"a"*40}
            return {"type":"file","path":"llama-service","encoding":"base64",
                    "size":len(raw),"sha":digest,"content":base64.b64encode(raw).decode()}
        cfg=m.CONFIG.read_bytes(); plist=m.old_plist(); self.calls.clear()
        with patch.object(m,"github_json",fetch):
            with patch.object(m,"confirm",lambda _:False): self.cli("--self-update")
            self.assertEqual(m.DEST.read_bytes(),current)
            self.cli("--self-update")
        self.assertEqual(m.DEST.read_bytes(),raw)
        self.assertEqual(m.CONFIG.read_bytes(),cfg); self.assertEqual(m.old_plist(),plist)
        self.assertEqual(self.calls,[])
        self.assertTrue(all(c in ("commits/main","contents/llama-service?ref="+"a"*40) for c in calls))

    def test_self_update_bad_blob_bad_syntax_downgrade_or_foreign(self):
        self.install()
        current=m.DEST.read_bytes()
        def attempt(raw,error,sha=None):
            digest=sha or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            listing={"type":"file","path":"llama-service","encoding":"base64","size":len(raw),
                     "sha":digest,"content":base64.b64encode(raw).decode()}
            with patch.object(m,"github_json",lambda endpoint:{"sha":"a"*40} if endpoint=="commits/main" else listing):
                self.cli("--self-update",error=error)
            self.assertEqual(m.DEST.read_bytes(),current)
        attempt(current,"SHA/size mismatch","0"*40)
        attempt(current+b"\nINVALID SYNTAX!","Invalid manager source")
        attempt(current.replace(b'VERSION = "0.3.0"',b'VERSION = "0.2.0"'),"downgrade")
        m.DEST.write_text("#!/bin/sh\necho external")
        self.cli("--self-update",error="Unrecognized manager source")
        self.assertEqual(m.DEST.read_text(),"#!/bin/sh\necho external")

    def test_self_update_refuses_symlink(self):
        self.install()
        m.DEST.unlink(); m.DEST.symlink_to(self.binary)
        self.cli("--self-update",error="Recognized installed manager")
        self.assertEqual(self.binary.read_text(),"fake executable")

    def test_only_canonical_commands_and_grouped_help(self):
        # Run real CLI entry point, not a mocked service.
        help_result=subprocess.run([sys.executable,str(SOURCE),"--help"],capture_output=True,text=True)
        self.assertEqual(help_result.returncode,0)
        self.assertIn("usage: llama-service COMMAND [OPTIONS]",help_result.stdout)
        for title in ("Installation","Service","Models","Parameters / configuration","Maintenance / diagnostics","Options"):
            self.assertIn(title+":",help_result.stdout)
        for flag in ("--compare","--list-models","--set-context","--idle-timeout","--disk-usage"):
            self.assertNotIn(flag,help_result.stdout)
        for args in (["--test","--compare"],["--list-models"],["--set-context","8192"],
                     ["--idle-timeout","300"],["--disk-usage"],["--list-mod"],["-h"],
                     ["install"],["model"],["models"],["start"],["stop"],["enable"],["disable"],
                     ["restart"],["status"],["logs"],["update"],["uninstall"],["help"],
                     ["--start","--stop"],[]):
            with self.subTest(args=args):
                run=subprocess.run([sys.executable,str(SOURCE),*args,"--dry-run"],capture_output=True,text=True)
                self.assertEqual(run.returncode,2,run.stdout+run.stderr)
        self.assertFalse(m.ROOT.exists())

    def test_merged_list_models_verified_managed_storage(self):
        self.install()
        default=m.DEFAULT["model"]
        original=m.installed_index()[default]
        duplicate="someone/duplicate-GGUF:Q4_K_M"
        missing=m.PRESETS["Granite 4.2 3B"]
        wrong_size=m.PRESETS["Qwen3.5 2B"]
        invalid_header=m.PRESETS["MiniCPM5 2B"]
        for ident in (missing,wrong_size,invalid_header):
            self.fake_download(ident)
        m.model_path(missing).unlink()
        bad=m.model_path(wrong_size); bad.write_bytes(bad.read_bytes()+b"x")
        bad=m.model_path(invalid_header); bad.write_bytes(b"XXXX"+bad.read_bytes()[4:])
        index=m.installed_index(); index[duplicate]=original.copy(); m.atomic_json(m.INDEX,index)
        # List does not rehash multi-GB models and does not trust missing/invalid file metadata alone.
        with patch.object(m.hashlib,"sha256",side_effect=AssertionError("Listing should not hash files")):
            result=json.loads(self.cli("--list-model","--json"))
        self.assertEqual(set(result),{"models","unique_model_bytes"})
        records={x["id"]:x for x in result["models"]}
        for ident in (default,duplicate):
            item=records[ident]
            self.assertTrue(item["downloaded"])
            self.assertEqual(item["bytes"],original["size"])
            self.assertEqual(item["sha256"],original["sha256"])
        for ident in (missing,wrong_size,invalid_header,m.PRESETS["Qwen2.5-Coder 1.5B"]):
            self.assertFalse(records[ident]["downloaded"])
            self.assertEqual(records[ident]["bytes"],0)
            self.assertIsNone(records[ident]["sha256"])
        self.assertEqual(result["unique_model_bytes"],original["size"])
        self.assertIn("Total unique managed model storage:",self.cli("--list-model"))

    def test_set_params_context_and_idle_replaces_removed_commands(self):
        self.install()
        self.cli("--set-params","context=8192","idle_seconds=20")
        self.assertEqual(m.settings()["context"],8192)
        self.assertEqual(m.settings()["idle_seconds"],20)
        args=plistlib.loads(m.PLIST.read_bytes())["ProgramArguments"]
        self.assertEqual(args[args.index("--sleep-idle-seconds")+1],"20")
        self.cli("--set-params","idle_seconds=0",error="idle_seconds")
        self.assertEqual(m.settings()["idle_seconds"],20)
        self.cli("--set-params","idle_seconds=-1")
        self.assertEqual(m.settings()["idle_seconds"],-1)
        self.assertNotIn("--sleep-idle-seconds",plistlib.loads(m.PLIST.read_bytes())["ProgramArguments"])

    def test_hf_resolver_exact_quant(self):
        listing={"sha":"a"*40,"siblings":[{"rfilename":"Model-Q4_K_M.gguf","lfs":{"size":10,"sha256":"b"*64}},{"rfilename":"Model-Q8_0.gguf","lfs":{"size":10,"sha256":"c"*64}}]}
        with patch.object(m,"request_json",lambda *a,**kw:listing):
            info=m.resolve_model(m.DEFAULT["model"])
            self.assertEqual(info["sha256"],"b"*64)
            self.assertIn("a"*40,info["url"])


ORIGINAL_DOWNLOAD=m.download_model
if __name__=="__main__":
    unittest.main(verbosity=2)
