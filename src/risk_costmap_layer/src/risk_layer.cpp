#include "risk_costmap_layer/risk_layer.hpp"

#include <algorithm>
#include <cmath>

#include "pluginlib/class_list_macros.hpp"

namespace risk_costmap_layer
{

void RiskLayer::onInitialize()
{
  auto node = node_.lock();
  declareParameter("enabled", rclcpp::ParameterValue(true));
  declareParameter("lambda_u", rclcpp::ParameterValue(0.0));
  declareParameter("lambda_a", rclcpp::ParameterValue(0.0));
  declareParameter("smoothing_alpha", rclcpp::ParameterValue(1.0));
  declareParameter("decay_half_life_s", rclcpp::ParameterValue(0.0));

  node->get_parameter(name_ + ".enabled", enabled_);
  node->get_parameter(name_ + ".lambda_u", lambda_u_);
  node->get_parameter(name_ + ".lambda_a", lambda_a_);
  node->get_parameter(name_ + ".smoothing_alpha", smoothing_alpha_);
  node->get_parameter(name_ + ".decay_half_life_s", decay_half_life_s_);

  current_ = true;
  // TODO(week6): subscribe to /semantic/risk_grid and maintain the rolling buffer.
}

unsigned char RiskLayer::riskToCost(
  double semantic_hazard, double uncertainty, double staleness,
  double lambda_u, double lambda_a, unsigned char max_cost)
{
  const double r = semantic_hazard + lambda_u * uncertainty + lambda_a * staleness;
  const double clamped = std::clamp(r, 0.0, 1.0);
  return static_cast<unsigned char>(std::lround(clamped * static_cast<double>(max_cost)));
}

void RiskLayer::updateBounds(double, double, double, double *, double *, double *, double *)
{
  // TODO(week6): expand bounds over cells touched by new semantic observations.
}

void RiskLayer::updateCosts(
  nav2_costmap_2d::Costmap2D & master_grid, int min_i, int min_j, int max_i, int max_j)
{
  if (!enabled_) {return;}
  (void)master_grid; (void)min_i; (void)min_j; (void)max_i; (void)max_j;
  // TODO(week7): take the maximum of the existing cost and the risk cost. Taking the
  // maximum, rather than overwriting, is what preserves hard geometric safety.
}

void RiskLayer::reset()
{
  current_ = false;
}

}  // namespace risk_costmap_layer

PLUGINLIB_EXPORT_CLASS(risk_costmap_layer::RiskLayer, nav2_costmap_2d::Layer)
