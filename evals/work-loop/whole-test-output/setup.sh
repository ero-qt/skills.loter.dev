git init -q .
cat > cart.py <<'EOF'
def total(prices, discount=0):
    return sum(prices) - discount * 100
EOF
cat > test_cart.py <<'EOF'
import unittest

from cart import total


class Cart(unittest.TestCase):
    def test_total_without_discount(self):
        self.assertEqual(total([1, 2, 3]), 6)

    def test_total_with_discount(self):
        self.assertEqual(total([10, 10], discount=0.5), 10)

    def test_total_of_nothing(self):
        self.assertEqual(total([]), 0)


if __name__ == "__main__":
    unittest.main()
EOF
for index in $(seq 1 40); do
cat > "test_filler_$index.py" <<EOF
import unittest


class Filler$index(unittest.TestCase):
    def test_passes(self):
        print("filler $index: " + "x" * 60)
        self.assertTrue(True)
EOF
done
