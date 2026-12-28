import json
import os
from unittest.mock import patch
from pathlib import Path
import tempfile
import unittest
from engine import registry
from engine.cli import parser
from engine.common import SafeError, safe


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()/'manager'
        self.native=Path(self.temp.name).resolve()/'native'
        self.native.mkdir()
        self.assertEqual(registry.initialize(self.root,self.native),[{'Id':'native','Name':'Existing Codex','Mode':'Native'}])

    def add_profile(self):
        return registry.add(self.root,self.native,'Example profile',True)

    def test_consent_required_and_no_credentials_copied(self):
        sentinel=self.native/'auth.json'; sentinel.write_text('fictional-test-data')
        with self.assertRaises(SafeError): registry.add(self.root,self.native,'Example profile',False)
        p=self.add_profile()
        home=self.root/'profiles'/p['Id']/'codex-home'
        self.assertEqual((home/'config.toml').read_text(),'cli_auth_credentials_store = "file"\n')
        self.assertFalse((home/'auth.json').exists())
        self.assertEqual(sentinel.read_text(),'fictional-test-data')

    def test_existing_auth_content_and_db_never_changed(self):
        p=self.add_profile(); key=p['Id']; home=self.root/'profiles'/key/'codex-home'
        auth=home/'auth.json'; db=home/'state_5.sqlite'; auth.write_bytes(b'fictional-sentinel'); db.write_bytes(b'db-sentinel')
        config=(home/'config.toml').read_bytes()
        registry.guard(self.root,self.native,key,launch=True)
        registry.rename(self.root,self.native,key,'Renamed')
        registry.remove(self.root,self.native,key)
        self.assertEqual(auth.read_bytes(),b'fictional-sentinel')
        self.assertEqual(db.read_bytes(),b'db-sentinel')
        self.assertEqual((home/'config.toml').read_bytes(),config)
        self.assertEqual(len(registry.list_public(self.root,self.native)),1)

    def test_legacy_registration_compatible_but_email_not_returned(self):
        data=json.loads((self.root/'profiles.json').read_text()); data['Profiles'][0]['Email']='fictional@example.invalid'
        (self.root/'profiles.json').write_text(json.dumps(data))
        self.assertNotIn('Email',registry.list_public(self.root,self.native)[0])
        registry.guard(self.root,self.native,'native',launch=True)
        self.assertEqual(json.loads((self.root/'profiles.json').read_text())['Profiles'][0]['Email'],'fictional@example.invalid')

    def test_wrong_store_and_invalid_toml_not_overwritten(self):
        key=self.add_profile()['Id']; cfg=self.root/'profiles'/key/'codex-home'/'config.toml'
        for content in ('cli_auth_credentials_store = "keyring"\n','broken = ['):
            cfg.write_text(content)
            with self.assertRaises(SafeError): registry.guard(self.root,self.native,key,launch=True)
            self.assertEqual(cfg.read_text(),content)

    def test_isolation_rejects_storage_override(self):
        key=self.add_profile()['Id']; cfg=self.root/'profiles'/key/'codex-home'/'config.toml'
        cfg.write_text('cli_auth_credentials_store = "file"\nsqlite_home = "other"\n')
        with self.assertRaises(SafeError): registry.guard(self.root,self.native,key,launch=True)
        cfg.write_text('cli_auth_credentials_store = "file"\n')
        with patch.dict(os.environ, {'OPENAI_API_KEY':'fictional-sentinel'}):
            with self.assertRaisesRegex(SafeError,'override'): registry.guard(self.root,self.native,key,launch=True)

    def test_pending_legacy_journal_blocks_actions(self):
        folder=self.root/'v4'/'backups'/('1'*32); folder.mkdir(parents=True)
        journal=folder/'journal.json'
        journal.write_text(json.dumps({'status':'prepared','profiles':['native']}))
        for action in (lambda:registry.guard(self.root,self.native,'native',launch=True),
                       lambda:registry.rename(self.root,self.native,'native','New'),
                       lambda:registry.add(self.root,self.native,'New',True)):
            with self.assertRaises(SafeError): action()
        journal.write_text(json.dumps({'status':'rolled-back','profiles':['native']}))
        self.assertEqual(registry.guard(self.root,self.native,'native',launch=True)['profile'],'native')

    def test_bad_labels_and_unsupported_paths(self):
        for label in ('','x\x1b[31m','x\u202ey','foo/bar','x'*65):
            with self.assertRaises(SafeError): registry.name_value(label)
        for path in ('../escape','C:\\outside','file:stream','CON'):
            with self.assertRaises(SafeError): safe(self.root,path)

    def test_symlink_refused_when_supported(self):
        elsewhere=Path(self.temp.name)/'outside'; elsewhere.mkdir()
        link=self.root/'linked'
        try: link.symlink_to(elsewhere,target_is_directory=True)
        except OSError: self.skipTest('Creating local symlinks requires extra permission on this host')
        with self.assertRaises(SafeError): safe(self.root,'linked/file')

    def test_no_sensitive_cli_actions(self):
        choices=next(a.choices for a in parser()._actions if a.dest=='command')
        self.assertEqual(set(choices),{'init','profiles','memory-report','launchable','smart-opened','manageable','desktop-roots','memory-boost','stop-background','remove-profile','rename-profile','add-profile','auto-stop','profile-status'})

if __name__=='__main__': unittest.main()
