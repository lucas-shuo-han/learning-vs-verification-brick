import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import experiment_driver as driver

class ResumeTests(unittest.TestCase):
    def test_legacy_checkpoint_path_resolved_only_with_matching_provenance(self):
        with tempfile.TemporaryDirectory(dir=driver.ROOT/'temp',prefix='driver-legacy-') as tmp:
            home=Path(tmp);self.setup_files(home)
            for job in (home/'c1/jobs').glob('*'):
                (job/'configuration.json').write_text(json.dumps({'checkpoint':'old/local/path','remote_checkpoint':'16to30_partial'}))
                (job/'dispatch.json').write_text(json.dumps({'checkpoint':'16to30_partial'}))
                receipt=next(job.glob('*/receipt.json'));d=json.loads(receipt.read_text());d['checkpoint']='old/local/path';receipt.write_text(json.dumps(d))
            self.assertTrue(all(r['checkpoint']=='16to30_partial' for r in driver.receipts(home/'c1')))
            self.assertTrue(all(r['legacy_checkpoint_metadata']=='old/local/path' for r in driver.receipts(home/'c1')))
    def setup_files(self,home,error=None):
        cases=[{'sample_id':f'sample-{i:04d}','object_id':str(i),'prompt':'task'} for i in [1,2]]
        path=home/'cases.json';path.write_text(json.dumps({'train':cases}))
        for case in cases:
            receipt=home/'c1/jobs'/f'{case["sample_id"]}_s42'/case['sample_id']/'receipt.json'
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({**case,'seed':42,'checkpoint':'16to30_partial','finalized':False,'error':error,'repeated_action':False}))
        return path
    def test_restart_pilot_counts_only_requested_work(self):
        with tempfile.TemporaryDirectory(dir=driver.ROOT/'temp',prefix='driver-resume-') as tmp:
            home=Path(tmp);cases=self.setup_files(home)
            with patch.object(driver,'HOME',home),patch.object(driver,'LIVE',home),patch.object(driver,'wait_pool') as wait,patch.object(driver,'health',return_value={'ready':True}):
                result=driver.batch('c1','16to30_partial',cases,limit_cases=1)
                wait.assert_not_called()
            self.assertEqual(result['completed'],1)
    def test_error_receipt_is_not_accepted_as_completed(self):
        with tempfile.TemporaryDirectory(dir=driver.ROOT/'temp',prefix='driver-error-') as tmp:
            home=Path(tmp);cases=self.setup_files(home,'network error')
            with patch.object(driver,'HOME',home),patch.object(driver,'LIVE',home),patch.object(driver,'wait_pool'),patch.object(driver,'health',return_value={'ready':True}):
                with self.assertRaisesRegex(RuntimeError,'error receipt'):driver.batch('c1','16to30_partial',cases,limit_cases=1)

if __name__=='__main__':unittest.main()
