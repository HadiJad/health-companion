"""مسیرهای ثبت‌های روزانه (وزن تا استرس و مواد غذایی)."""

from django.urls import path

from . import meal_plan_views, views

app_name = "tracking"

urlpatterns = [
    path("weight/", views.WeightListView.as_view(), name="weight_list"),
    path("weight/new/", views.WeightCreateView.as_view(), name="weight_create"),
    path("weight/<int:pk>/edit/", views.WeightUpdateView.as_view(), name="weight_update"),
    path("weight/<int:pk>/delete/", views.WeightDeleteView.as_view(), name="weight_delete"),

    path("water/", views.WaterListView.as_view(), name="water_list"),
    path("water/new/", views.WaterCreateView.as_view(), name="water_create"),
    path("water/<int:pk>/edit/", views.WaterUpdateView.as_view(), name="water_update"),
    path("water/<int:pk>/delete/", views.WaterDeleteView.as_view(), name="water_delete"),

    path("food/", views.FoodListView.as_view(), name="food_list"),
    path("food/new/", views.FoodCreateView.as_view(), name="food_create"),
    path("food/<int:pk>/edit/", views.FoodUpdateView.as_view(), name="food_update"),
    path("food/<int:pk>/delete/", views.FoodDeleteView.as_view(), name="food_delete"),

    path("exercise/", views.ExerciseListView.as_view(), name="exercise_list"),
    path("exercise/new/", views.ExerciseCreateView.as_view(), name="exercise_create"),
    path("exercise/<int:pk>/edit/", views.ExerciseUpdateView.as_view(), name="exercise_update"),
    path("exercise/<int:pk>/delete/", views.ExerciseDeleteView.as_view(), name="exercise_delete"),

    path("sleep/", views.SleepListView.as_view(), name="sleep_list"),
    path("sleep/new/", views.SleepCreateView.as_view(), name="sleep_create"),
    path("sleep/<int:pk>/edit/", views.SleepUpdateView.as_view(), name="sleep_update"),
    path("sleep/<int:pk>/delete/", views.SleepDeleteView.as_view(), name="sleep_delete"),

    path("supplements/", views.SupplementListView.as_view(), name="supplement_list"),
    path("supplements/new/", views.SupplementCreateView.as_view(), name="supplement_create"),
    path("supplements/<int:pk>/edit/", views.SupplementUpdateView.as_view(), name="supplement_update"),
    path("supplements/<int:pk>/delete/", views.SupplementDeleteView.as_view(), name="supplement_delete"),

    path("stress/", views.StressListView.as_view(), name="stress_list"),
    path("stress/new/", views.StressCreateView.as_view(), name="stress_create"),
    path("stress/<int:pk>/edit/", views.StressUpdateView.as_view(), name="stress_update"),
    path("stress/<int:pk>/delete/", views.StressDeleteView.as_view(), name="stress_delete"),

    path("ingredients/", views.IngredientListView.as_view(), name="ingredient_list"),
    path("ingredients/new/", views.IngredientCreateView.as_view(), name="ingredient_create"),
    path("ingredients/<int:pk>/edit/", views.IngredientUpdateView.as_view(), name="ingredient_update"),
    path("ingredients/<int:pk>/delete/", views.IngredientDeleteView.as_view(), name="ingredient_delete"),

    path("meal-plan/", meal_plan_views.MealPlanHomeView.as_view(), name="meal_plan"),
    path("meal-plan/<int:pk>/", meal_plan_views.MealPlanDetailView.as_view(), name="meal_plan_detail"),
    path("meal-plan/<int:pk>/delete/", meal_plan_views.MealPlanDeleteView.as_view(), name="meal_plan_delete"),
]
