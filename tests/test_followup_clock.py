"""Prospective clock repair must fail closed before goals on bad readback."""
import json
import sys
from types import SimpleNamespace
from rcn.followup_clock import COSTMAP_NODES, install


def test_costmap_child_readback_and_original_node_preservation(monkeypatch,tmp_path):
    visited=[]
    class Client:
        def __init__(self,node,name):self.name=name
        def wait_for_services(self,timeout_sec):return True
        def get_parameters(self,names):
            visited.append(self.name)
            return SimpleNamespace(done=lambda:True,result=lambda:SimpleNamespace(values=[SimpleNamespace(type=1,bool_value=True)]))
    monkeypatch.setitem(sys.modules,'rclpy.parameter_client',SimpleNamespace(AsyncParameterClient=Client))
    episode=SimpleNamespace(NAV2_PARAMETER_NODES=('planner_server',),enable_nav2_sim_time=lambda n,t:True)
    path=tmp_path/'clock.json'; install(episode,path)
    assert episode.enable_nav2_sim_time(None,2)
    assert visited==['planner_server',*COSTMAP_NODES]
    assert json.loads(path.read_text())['complete']


def test_false_clock_readback_blocks_success(monkeypatch,tmp_path):
    class Client:
        def __init__(self,node,name):pass
        def wait_for_services(self,timeout_sec):return True
        def get_parameters(self,names):
            return SimpleNamespace(done=lambda:True,result=lambda:SimpleNamespace(values=[SimpleNamespace(type=1,bool_value=False)]))
    monkeypatch.setitem(sys.modules,'rclpy.parameter_client',SimpleNamespace(AsyncParameterClient=Client))
    episode=SimpleNamespace(NAV2_PARAMETER_NODES=(),enable_nav2_sim_time=lambda n,t:True)
    path=tmp_path/'clock.json';install(episode,path)
    assert not episode.enable_nav2_sim_time(None,2)
    assert not json.loads(path.read_text())['complete']
