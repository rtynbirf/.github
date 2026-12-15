from __future__ import annotations
import copy, importlib.util, unittest
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("validator",ROOT/"protocol/gates/validate.py")
validator=importlib.util.module_from_spec(spec); spec.loader.exec_module(validator)
class GateTests(unittest.TestCase):
 def setUp(self):
  self.p=yaml.safe_load((ROOT/"protocol/protocol.yaml").read_text())
  self.h=yaml.safe_load((ROOT/"protocol/hypotheses.yaml").read_text())
  self.e=yaml.safe_load((ROOT/"protocol/evidence/index.yaml").read_text())
 def test_valid_source(self): self.assertEqual([],validator.validate(self.p,self.h,self.e))
 def test_missing_kill_criterion(self):
  h=copy.deepcopy(self.h); h["hypotheses"][0]["kill_criterion"]=""
  self.assertTrue(any("kill_criterion" in x for x in validator.validate(self.p,h,self.e)))
 def test_dangling_evidence(self):
  h=copy.deepcopy(self.h); h["hypotheses"][0]["evidence_ids"]=["Q-404"]
  self.assertTrue(any("dangling evidence" in x for x in validator.validate(self.p,h,self.e)))
 def test_external_attribution_requires_quote_reference(self):
  h=copy.deepcopy(self.h); h["hypotheses"][0]["source_kind"]="direct"
  self.assertTrue(any("requires evidence" in x for x in validator.validate(self.p,h,self.e)))
 def test_inference_requires_evidence(self):
  h=copy.deepcopy(self.h); h["hypotheses"][0]["source_kind"]="inference"
  self.assertTrue(any("requires evidence" in x for x in validator.validate(self.p,h,self.e)))
 def test_missing_environment_section(self):
  p=copy.deepcopy(self.p); p["required_sections"].remove("Environment")
  self.assertTrue(any("canonical section set" in x for x in validator.validate(p,self.h,self.e)))
 def test_stop_limit_must_be_integer(self):
  p=copy.deepcopy(self.p); p["stop_limits"]["tool_calls"]="forty"
  self.assertTrue(any("positive integer" in x for x in validator.validate(p,self.h,self.e)))
 def test_duplicate_hypothesis_id(self):
  h=copy.deepcopy(self.h); h["hypotheses"].append(copy.deepcopy(h["hypotheses"][0]))
  self.assertTrue(any("duplicate hypothesis id" in x for x in validator.validate(self.p,h,self.e)))
 def test_evidence_requires_exact_quote(self):
  e={"evidence":[{"id":"Q1","url":"https://example.test","accessed":"2026-12-15","quote":"","context":"paragraph","claim_type":"direct"}]}
  h=copy.deepcopy(self.h); h["hypotheses"][0]["source_kind"]="direct"; h["hypotheses"][0]["evidence_ids"]=["Q1"]
  self.assertTrue(any("quote is required" in x for x in validator.validate(self.p,h,e)))
 def test_state_schema_and_done_gate(self):
  valid={"status":"DONE","stop_reason":"COMPLETED","done":["implemented"],"not_done":[],"verified":["tests pass"],"not_verified":[],"files_changed":["a.py"]}
  self.assertTrue(any("cannot be DONE" in x for x in validator.validate_state(valid,"unknown")))
  self.assertEqual([],validator.validate_state(valid,"pass"))
 def test_state_invalid_enum_and_list_type(self):
  invalid={"status":"FINISHED","stop_reason":"COMPLETED","done":"not-a-list","not_done":[],"verified":[],"not_verified":[],"files_changed":[]}
  errors=validator.validate_state(invalid,"pass")
  self.assertTrue(any("status" in x for x in errors))
  self.assertTrue(any("done must be a list" in x for x in errors))
 def test_state_contract_enum_is_exact(self):
  p=copy.deepcopy(self.p); p["state_contract"]["required_fields"]["status"]=["DONE","MAYBE"]
  self.assertTrue(any("status enum" in x for x in validator.validate(p,self.h,self.e)))
 def test_role_card_schema_is_complete(self):
  p=copy.deepcopy(self.p); p["topology"]["role_card_required_fields"].remove("evidence_required")
  self.assertTrue(any("role card" in x for x in validator.validate(p,self.h,self.e)))
if __name__=="__main__": unittest.main()
