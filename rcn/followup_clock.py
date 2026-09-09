"""Prospective-only Nav2 clock correction with mandatory parameter readback."""
import time

COSTMAP_NODES = ('global_costmap/global_costmap', 'local_costmap/local_costmap')


def install(episode, evidence_path):
    from rclpy.parameter_client import AsyncParameterClient
    from rcn.supplementary import write_json
    original = episode.enable_nav2_sim_time
    episode.NAV2_PARAMETER_NODES = tuple(dict.fromkeys(episode.NAV2_PARAMETER_NODES + COSTMAP_NODES))

    def verified(node, timeout_s):
        if not original(node, timeout_s):
            return False
        records=[]
        deadline=time.monotonic()+timeout_s
        for name in episode.NAV2_PARAMETER_NODES:
            client=AsyncParameterClient(node,name)
            remaining=deadline-time.monotonic()
            if remaining<=0 or not client.wait_for_services(timeout_sec=remaining):
                return False
            future=client.get_parameters(['use_sim_time'])
            while not future.done() and time.monotonic()<deadline:
                time.sleep(.05)
            if not future.done(): return False
            values=future.result().values
            success=len(values)==1 and values[0].type==1 and values[0].bool_value
            records.append({'node':name,'use_sim_time':bool(success)})
            write_json(evidence_path,{'nodes':records,'complete':len(records)==len(episode.NAV2_PARAMETER_NODES) and all(r['use_sim_time'] for r in records)})
            if not success: return False
        return True
    episode.enable_nav2_sim_time=verified
