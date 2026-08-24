#include <gtest/gtest.h>

#include "nav2_costmap_2d/cost_values.hpp"
#include "risk_costmap_layer/risk_layer.hpp"

using risk_costmap_layer::RiskLayer;

TEST(RiskLayer, RiskCostIsMonotonicInHazardAndUncertainty)
{
  const auto low = RiskLayer::riskToCost(0.2, 0.1, 0.0, 0.3, 0.0, 252);
  const auto more_hazard = RiskLayer::riskToCost(0.4, 0.1, 0.0, 0.3, 0.0, 252);
  const auto more_uncertain = RiskLayer::riskToCost(0.2, 0.6, 0.0, 0.3, 0.0, 252);
  EXPECT_GE(more_hazard, low);
  EXPECT_GE(more_uncertain, low);
  EXPECT_LE(more_hazard, 252);
  EXPECT_LE(more_uncertain, 252);
}

TEST(RiskLayer, MaximumFusionNeverLowersGeometry)
{
  EXPECT_EQ(RiskLayer::mergeCost(180, 40), 180);
  EXPECT_EQ(RiskLayer::mergeCost(40, 180), 180);
  EXPECT_EQ(
    RiskLayer::mergeCost(nav2_costmap_2d::LETHAL_OBSTACLE, 252),
    nav2_costmap_2d::LETHAL_OBSTACLE);
  EXPECT_EQ(
    RiskLayer::mergeCost(nav2_costmap_2d::NO_INFORMATION, 252),
    nav2_costmap_2d::NO_INFORMATION);
}
