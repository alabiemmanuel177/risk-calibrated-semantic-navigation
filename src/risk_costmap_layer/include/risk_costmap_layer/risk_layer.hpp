// Risk layer: R(c) = sum_k w_k p(k|c) + lambda_u U(c) + lambda_a A(c)
//
// Invariants enforced by tests/test_cost_monotonicity:
//   1. Increasing U(c) never lowers the cost of an otherwise identical cell.
//   2. The layer never lowers cost below the underlying obstacle layer.
//   3. LETHAL_OBSTACLE from geometry is never overwritten by a semantic estimate.
#ifndef RISK_COSTMAP_LAYER__RISK_LAYER_HPP_
#define RISK_COSTMAP_LAYER__RISK_LAYER_HPP_

#include <string>
#include <mutex>
#include <optional>
#include <vector>

#include "nav_msgs/msg/occupancy_grid.hpp"
#include "nav2_costmap_2d/layer.hpp"
#include "nav2_costmap_2d/layered_costmap.hpp"

namespace risk_costmap_layer
{

class RiskLayer : public nav2_costmap_2d::Layer
{
public:
  RiskLayer() = default;

  void onInitialize() override;
  void updateBounds(
    double robot_x, double robot_y, double robot_yaw,
    double * min_x, double * min_y, double * max_x, double * max_y) override;
  void updateCosts(
    nav2_costmap_2d::Costmap2D & master_grid,
    int min_i, int min_j, int max_i, int max_j) override;
  void reset() override;
  bool isClearable() override {return true;}

  /// Pure function so the invariants are unit-testable without a running ROS graph.
  static unsigned char riskToCost(
    double semantic_hazard,      // sum_k w_k p(k|c), in [0, 1]
    double uncertainty,          // U(c), normalised to [0, 1]
    double staleness,            // A(c), normalised to [0, 1]
    double lambda_u,
    double lambda_a,
    unsigned char max_cost);

  /// Maximum fusion is the safety invariant: semantic evidence never clears geometry.
  static unsigned char mergeCost(unsigned char master_cost, unsigned char risk_cost);

private:
  void riskGridCallback(nav_msgs::msg::OccupancyGrid::SharedPtr msg);

  rclcpp::Subscription<nav_msgs::msg::OccupancyGrid>::SharedPtr risk_subscription_;
  std::optional<nav_msgs::msg::OccupancyGrid> risk_grid_;
  rclcpp::Time last_grid_time_{0, 0, RCL_ROS_TIME};
  std::mutex grid_mutex_;
  double lambda_u_{0.0};
  double lambda_a_{0.0};
  double smoothing_alpha_{1.0};
  double decay_half_life_s_{0.0};
  unsigned char max_cost_{252};   // 253-255 reserved by Nav2
  bool enabled_{true};
};

}  // namespace risk_costmap_layer

#endif  // RISK_COSTMAP_LAYER__RISK_LAYER_HPP_
