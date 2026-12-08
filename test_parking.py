"""EduParking unit tests. No mocks and no pytest fixtures; state is reset with setup_method."""
from datetime import datetime, timedelta
import pytest

from parking_app import (
    ParkingLot, is_valid_plate, parked_hours, parking_fee,
    occupancy_rate, LOST_TICKET
)

IN = datetime(2026, 1, 10, 8, 0, 0)
OUT = IN + timedelta(hours=2)
PLATE = "59A-12345"


class TestReq01PlateFormat:
    def test_positive_standard_plate_is_valid(self):
        assert is_valid_plate("59A-12345") is True

    @pytest.mark.parametrize("plate", ["", "59a-12345", "59A12345", "59A-1234", "5A-12345", "59AB-12345"])
    def test_negative_wrong_plate_format_is_rejected(self, plate):
        assert is_valid_plate(plate) is False

    @pytest.mark.parametrize("plate", ["00A-00000", "99Z-99999"])
    def test_edge_plate_digit_bounds_are_valid(self, plate):
        assert is_valid_plate(plate) is True


class TestReq02ParkedHours:
    def test_positive_sixty_one_minutes_rounds_up_to_two_hours(self):
        assert parked_hours(IN, IN + timedelta(minutes=61)) == 2

    def test_negative_checkout_before_checkin_raises_invalid_time(self):
        with pytest.raises(ValueError, match="INVALID_TIME"):
            parked_hours(IN, IN - timedelta(seconds=1))

    @pytest.mark.parametrize("minutes, expected", [(0, 1), (60, 1), (120, 2)])
    def test_edge_minimum_and_exact_hour_boundaries(self, minutes, expected):
        assert parked_hours(IN, IN + timedelta(minutes=minutes)) == expected


class TestReq03MotorbikeFee:
    def test_positive_four_hours_use_base_fee(self):
        assert parking_fee("MOTORBIKE", 4) == 5_000

    def test_positive_five_hours_add_one_hour_fee(self):
        assert parking_fee("MOTORBIKE", 5) == 7_000

    def test_negative_zero_hours_raises_invalid_hours(self):
        with pytest.raises(ValueError, match="INVALID_HOURS"):
            parking_fee("MOTORBIKE", 0)

    @pytest.mark.parametrize("hours, expected", [(16, 29_000), (17, 30_000), (30, 30_000)])
    def test_edge_motorbike_fee_cap(self, hours, expected):
        assert parking_fee("MOTORBIKE", hours) == expected


class TestReq04CarFee:
    def test_positive_two_hours_use_base_fee(self):
        assert parking_fee("CAR", 2) == 20_000

    def test_positive_three_hours_add_one_hour_fee(self):
        assert parking_fee("CAR", 3) == 30_000

    @pytest.mark.parametrize("vehicle", ["TRUCK", "BICYCLE"])
    def test_negative_unknown_vehicle_is_rejected(self, vehicle):
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            parking_fee(vehicle, 1)

    @pytest.mark.parametrize("hours", [20, 21])
    def test_edge_car_fee_reaches_and_stays_at_cap(self, hours):
        assert parking_fee("CAR", hours) == 200_000

    def test_negative_checkin_rejects_unknown_vehicle(self):
        lot = ParkingLot(3)
        before = (lot.occupied, dict(lot.inside))
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            lot.check_in(PLATE, "TRUCK", IN)
        assert (lot.occupied, lot.inside) == before


class TestReq05OccupancyRate:
    def test_positive_one_of_four_is_twenty_five_percent(self):
        assert occupancy_rate(1, 4) == pytest.approx(25.0)

    @pytest.mark.parametrize("capacity", [0, -1])
    def test_negative_nonpositive_capacity_is_rejected(self, capacity):
        with pytest.raises(ValueError, match="INVALID_CAPACITY"):
            occupancy_rate(1, capacity)

    @pytest.mark.parametrize("occupied, capacity, expected", [(0, 10, 0.0), (10, 10, 100.0)])
    def test_edge_empty_and_full_lot_rates(self, occupied, capacity, expected):
        assert occupancy_rate(occupied, capacity) == pytest.approx(expected)


class TestReq06EntryEligibility:
    def setup_method(self):
        self.lot = ParkingLot(5)

    def teardown_method(self):
        self.lot = None

    def test_positive_valid_plate_without_debt_can_enter(self):
        assert self.lot.can_enter(PLATE) is True

    @pytest.mark.parametrize("debt, expected", [(99_999, True), (100_000, False), (100_001, False)])
    def test_edge_debt_must_be_strictly_below_limit(self, debt, expected):
        self.lot.debts[PLATE] = debt
        assert self.lot.can_enter(PLATE) is expected

    def test_negative_blacklisted_plate_cannot_enter(self):
        self.lot.blacklist.add(PLATE)
        assert self.lot.can_enter(PLATE) is False

    def test_negative_invalid_plate_cannot_enter(self):
        assert self.lot.can_enter("59a-12345") is False

    def test_negative_checkin_denied_without_changing_state(self):
        self.lot.debts[PLATE] = 100_000
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            self.lot.check_in(PLATE, "CAR", IN)
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before


class TestReq07SuccessfulCheckin:
    def setup_method(self):
        self.lot = ParkingLot(3)

    def teardown_method(self):
        self.lot = None

    def test_positive_checkin_records_vehicle_and_increments_occupied(self):
        self.lot.check_in(PLATE, "CAR", IN)
        assert self.lot.occupied == 1
        assert self.lot.inside[PLATE] == ("CAR", IN)

    def test_edge_first_vehicle_changes_empty_lot_to_one_occupied(self):
        assert self.lot.occupied == 0
        self.lot.check_in("51B-00001", "MOTORBIKE", IN)
        assert self.lot.occupied == 1


class TestReq08FullLot:
    def setup_method(self):
        self.lot = ParkingLot(1)
        self.lot.check_in("51B-00001", "CAR", IN)

    def teardown_method(self):
        self.lot = None

    def test_negative_full_lot_rejects_checkin_without_state_change(self):
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="LOT_FULL"):
            self.lot.check_in("52C-00002", "CAR", IN)
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before

    def test_edge_capacity_one_is_full_after_first_successful_checkin(self):
        assert self.lot.occupied == self.lot.capacity == 1
        assert list(self.lot.inside) == ["51B-00001"]


class TestReq09AlreadyInside:
    def setup_method(self):
        self.lot = ParkingLot(3)
        self.lot.check_in(PLATE, "CAR", IN)

    def teardown_method(self):
        self.lot = None

    def test_negative_duplicate_checkin_raises_and_keeps_occupied_unchanged(self):
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="ALREADY_INSIDE"):
            self.lot.check_in(PLATE, "CAR", IN + timedelta(minutes=5))
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before

    def test_positive_different_plate_can_enter_while_first_is_inside(self):
        self.lot.check_in("51B-00001", "MOTORBIKE", IN)
        assert self.lot.occupied == 2
        assert set(self.lot.inside) == {PLATE, "51B-00001"}


class TestReq10Checkout:
    def setup_method(self):
        self.lot = ParkingLot(3)
        self.lot.check_in(PLATE, "MOTORBIKE", IN)

    def teardown_method(self):
        self.lot = None

    def test_positive_checkout_returns_fee_and_updates_all_state(self):
        fee = self.lot.check_out(PLATE, IN + timedelta(minutes=121))
        assert fee == 5_000
        assert self.lot.occupied == 0
        assert PLATE not in self.lot.inside
        assert self.lot.revenue == 5_000

    def test_positive_revenue_accumulates_across_two_checkouts(self):
        self.lot.check_out(PLATE, IN + timedelta(minutes=121))
        self.lot.check_in("51B-00001", "MOTORBIKE", IN)
        self.lot.check_out("51B-00001", IN + timedelta(minutes=241))
        assert self.lot.revenue == 12_000
        assert self.lot.occupied == 0
        assert self.lot.inside == {}

    def test_negative_invalid_time_keeps_vehicle_and_revenue_unchanged(self):
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="INVALID_TIME"):
            self.lot.check_out(PLATE, IN - timedelta(minutes=1))
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before


class TestReq11NotInside:
    def setup_method(self):
        self.lot = ParkingLot(2)

    def teardown_method(self):
        self.lot = None

    def test_negative_checkout_unknown_plate_raises_not_inside(self):
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out(PLATE, OUT)
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before

    def test_edge_second_checkout_after_success_is_not_inside(self):
        self.lot.check_in(PLATE, "CAR", IN)
        self.lot.check_out(PLATE, IN + timedelta(minutes=61))
        before = (self.lot.occupied, dict(self.lot.inside), self.lot.revenue)
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out(PLATE, IN + timedelta(hours=2))
        assert (self.lot.occupied, self.lot.inside, self.lot.revenue) == before


class TestReq12LostTicket:
    def setup_method(self):
        self.lot = ParkingLot(2)
        self.lot.check_in(PLATE, "MOTORBIKE", IN)

    def teardown_method(self):
        self.lot = None

    def test_positive_lost_ticket_adds_surcharge_to_fee_and_revenue(self):
        fee = self.lot.check_out(PLATE, IN + timedelta(minutes=121), lost_ticket=True)
        assert fee == 5_000 + LOST_TICKET
        assert self.lot.revenue == fee
        assert self.lot.occupied == 0
        assert PLATE not in self.lot.inside

    def test_edge_lost_ticket_surcharge_is_added_once(self):
        fee = self.lot.check_out(PLATE, IN + timedelta(seconds=1), lost_ticket=True)
        assert fee == 5_000 + 50_000
        assert self.lot.revenue == 55_000
