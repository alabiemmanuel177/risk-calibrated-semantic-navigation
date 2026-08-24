#include "risk_costmap_layer/risk_layer.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <utility>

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
  declareParameter("max_cost", rclcpp::ParameterValue(252));
  declareParameter("risk_grid_topic", rclcpp::ParameterValue("/semantic/risk_grid"));

  node->get_parameter(name_ + ".enabled", enabled_);
  node->get_parameter(name_ + ".lambda_u", lambda_u_);
  node->get_parameter(name_ + ".lambda_a", lambda_a_);
  node->get_parameter(name_ + ".smoothing_alpha", smoothing_alpha_);
  node->get_parameter(name_ + ".decay_half_life_s", decay_half_life_s_);
  int max_cost = 252;
  std::string topic = "/semantic/risk_grid";
  node->get_parameter(name_ + ".max_cost", max_cost);
  node->get_parameter(name_ + ".risk_grid_topic", topic);
  max_cost_ = static_cast<unsigned char>(std::clamp(max_cost, 0, 252));
  smoothing_alpha_ = std::clamp(smoothing_alpha_, 0.0, 1.0);

  risk_subscription_ = node->create_subscription<nav_msgs::msg::OccupancyGrid>(
    topic, rclcpp::SensorDataQoS(),
    std::bind(&RiskLayer::riskGridCallback, this, std::placeholders::_1));

  current_ = true;
}

unsigned char RiskLayer::riskToCost(
  double semantic_hazard, double uncertainty, double staleness,
  double lambda_u, double lambda_a, unsigned char max_cost)
{
  const double r = semantic_hazard + lambda_u * uncertainty + lambda_a * staleness;
  const double clamped = std::clamp(r, 0.0, 1.0);
  return static_cast<unsigned char>(std::lround(clamped * static_cast<double>(max_cost)));
}

unsigned char RiskLayer::mergeCost(unsigned char master_cost, unsigned char risk_cost)
{
  return std::max(master_cost, risk_cost);
}

void RiskLayer::riskGridCallback(nav_msgs::msg::OccupancyGrid::SharedPtr msg)
{
  if (msg->info.resolution <= 0.0 || msg->data.size() !=
    static_cast<size_t>(msg->info.width) * static_cast<size_t>(msg->info.height))
  {
    auto node = node_.lock();
    if (node) {RCLCPP_WARN(node->get_logger(), "Ignoring malformed semantic risk grid");}
    return;
  }
  std::lock_guard<std::mutex> lock(grid_mutex_);
  if (risk_grid_ && smoothing_alpha_ < 1.0 &&
    risk_grid_->info.width == msg->info.width && risk_grid_->info.height == msg->info.height &&
    risk_grid_->info.resolution == msg->info.resolution &&
    risk_grid_->header.frame_id == msg->header.frame_id &&
    risk_grid_->info.origin.position.x == msg->info.origin.position.x &&
    risk_grid_->info.origin.position.y == msg->info.origin.position.y)
  {
    for (size_t i = 0; i < msg->data.size(); ++i) {
      if (msg->data[i] < 0) {continue;}
      const double old_value = risk_grid_->data[i] < 0 ? msg->data[i] : risk_grid_->data[i];
      msg->data[i] = static_cast<int8_t>(std::lround(
        smoothing_alpha_ * msg->data[i] + (1.0 - smoothing_alpha_) * old_value));
    }
  }
  risk_grid_ = *msg;
  auto node = node_.lock();
  if (node) {last_grid_time_ = node->now();}
  current_ = true;
}

void RiskLayer::updateBounds(
  double, double, double, double * min_x, double * min_y, double * max_x, double * max_y)
{
  std::lock_guard<std::mutex> lock(grid_mutex_);
  if (!enabled_ || !risk_grid_) {return;}
  if (risk_grid_->header.frame_id != layered_costmap_->getGlobalFrameID()) {return;}
  const auto & info = risk_grid_->info;
  const double x0 = info.origin.position.x;
  const double y0 = info.origin.position.y;
  *min_x = std::min(*min_x, x0);
  *min_y = std::min(*min_y, y0);
  *max_x = std::max(*max_x, x0 + info.width * info.resolution);
  *max_y = std::max(*max_y, y0 + info.height * info.resolution);
}

void RiskLayer::updateCosts(
  nav2_costmap_2d::Costmap2D & master_grid, int min_i, int min_j, int max_i, int max_j)
{
  if (!enabled_) {return;}
  std::lock_guard<std::mutex> lock(grid_mutex_);
  if (!risk_grid_) {return;}
  const auto & grid = *risk_grid_;
  if (grid.header.frame_id != layered_costmap_->getGlobalFrameID()) {
    auto node = node_.lock();
    if (node) {
      RCLCPP_WARN_THROTTLE(
        node->get_logger(), *node->get_clock(), 5000,
        "Ignoring semantic risk grid in frame '%s'; costmap frame is '%s'",
        grid.header.frame_id.c_str(), layered_costmap_->getGlobalFrameID().c_str());
    }
    return;
  }
  const auto & info = grid.info;
  auto node = node_.lock();
  double staleness = 0.0;
  if (node && decay_half_life_s_ > 0.0) {
    const double age = std::max(0.0, (node->now() - last_grid_time_).seconds());
    staleness = 1.0 - std::exp(-std::log(2.0) * age / decay_half_life_s_);
  }
  const int lo_i = std::max(min_i, 0);
  const int lo_j = std::max(min_j, 0);
  const int hi_i = std::min(max_i, static_cast<int>(master_grid.getSizeInCellsX()));
  const int hi_j = std::min(max_j, static_cast<int>(master_grid.getSizeInCellsY()));
  for (int j = lo_j; j < hi_j; ++j) {
    for (int i = lo_i; i < hi_i; ++i) {
      double wx, wy;
      master_grid.mapToWorld(i, j, wx, wy);
      const int gx = static_cast<int>(std::floor((wx - info.origin.position.x) / info.resolution));
      const int gy = static_cast<int>(std::floor((wy - info.origin.position.y) / info.resolution));
      if (gx < 0 || gy < 0 || gx >= static_cast<int>(info.width) ||
        gy >= static_cast<int>(info.height)) {continue;}
      const int8_t value = grid.data[static_cast<size_t>(gy) * info.width + gx];
      if (value < 0) {continue;}
      const auto semantic = riskToCost(
        static_cast<double>(value) / 100.0, 0.0, staleness,
        lambda_u_, lambda_a_, max_cost_);
      const auto existing = master_grid.getCost(i, j);
      master_grid.setCost(i, j, mergeCost(existing, semantic));
    }
  }
}

void RiskLayer::reset()
{
  std::lock_guard<std::mutex> lock(grid_mutex_);
  risk_grid_.reset();
  current_ = false;
}

}  // namespace risk_costmap_layer

PLUGINLIB_EXPORT_CLASS(risk_costmap_layer::RiskLayer, nav2_costmap_2d::Layer)
