#include "risk_costmap_layer/risk_layer.hpp"
#include "nav2_msgs/msg/costmap.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace research1_mechanism_audit
{
class AuditLayer : public risk_costmap_layer::RiskLayer
{
public:
  void onInitialize() override
  {
    risk_costmap_layer::RiskLayer::onInitialize();
    auto node = node_.lock();
    before_ = node->create_publisher<nav2_msgs::msg::Costmap>("~/audit_before", 10);
    after_ = node->create_publisher<nav2_msgs::msg::Costmap>("~/audit_after", 10);
    before_->on_activate();
    after_->on_activate();
  }

  void updateCosts(nav2_costmap_2d::Costmap2D & grid,
    int min_i, int min_j, int max_i, int max_j) override
  {
    auto node = node_.lock();
    if (!node) {return;}
    const auto stamp = node->now();
    auto pre = snapshot(grid, stamp);
    // Invoke the original implementation exactly once, with unchanged bounds.
    risk_costmap_layer::RiskLayer::updateCosts(grid, min_i, min_j, max_i, max_j);
    auto post = snapshot(grid, stamp);
    before_->publish(pre);
    after_->publish(post);
  }

private:
  nav2_msgs::msg::Costmap snapshot(nav2_costmap_2d::Costmap2D & grid,
    const rclcpp::Time & stamp)
  {
    nav2_msgs::msg::Costmap msg;
    msg.header.stamp = stamp;
    msg.header.frame_id = layered_costmap_->getGlobalFrameID();
    msg.metadata.update_time = stamp;
    msg.metadata.layer = name_;
    msg.metadata.resolution = grid.getResolution();
    msg.metadata.size_x = grid.getSizeInCellsX();
    msg.metadata.size_y = grid.getSizeInCellsY();
    msg.metadata.origin.position.x = grid.getOriginX();
    msg.metadata.origin.position.y = grid.getOriginY();
    msg.metadata.origin.orientation.w = 1.;
    const auto count = static_cast<size_t>(msg.metadata.size_x) * msg.metadata.size_y;
    msg.data.assign(grid.getCharMap(), grid.getCharMap() + count);
    return msg;
  }
  rclcpp_lifecycle::LifecyclePublisher<nav2_msgs::msg::Costmap>::SharedPtr before_, after_;
};
}
PLUGINLIB_EXPORT_CLASS(research1_mechanism_audit::AuditLayer, nav2_costmap_2d::Layer)
