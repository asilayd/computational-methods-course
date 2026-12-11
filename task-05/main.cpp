#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <vector>

constexpr double alpha = 9.0;
constexpr double left = 1.0;
constexpr double right = 4.0;

double exact_phi(double r) {
    return r * r * r - 24.0 * std::log(r);
}

double exact_u(double r) {
    return 3.0 * r * r - 24.0 / r;
}

std::vector<double> solve_potential(const std::vector<double>& r, double h) {
    const int n = static_cast<int>(r.size());
    std::vector<double> lower(n), diagonal(n), upper(n), rhs(n), phi(n);

    // Первая и последняя строки задают значения потенциала на границе.
    diagonal.front() = diagonal.back() = 1.0;
    rhs.front() = 1.0;
    rhs.back() = 64.0 - 24.0 * std::log(4.0);

    for (int i = 1; i < n - 1; ++i) {
        const double q = h / (2.0 * r[i]);
        lower[i] = 1.0 - q;
        diagonal[i] = -2.0;
        upper[i] = 1.0 + q;
        rhs[i] = h * h * alpha * r[i];
    }

    // Прямой ход прогонки: исключаем нижнюю диагональ.
    for (int i = 1; i < n; ++i) {
        const double factor = lower[i] / diagonal[i - 1];
        diagonal[i] -= factor * upper[i - 1];
        rhs[i] -= factor * rhs[i - 1];
    }

    phi.back() = rhs.back() / diagonal.back();
    for (int i = n - 2; i >= 0; --i) {
        phi[i] = (rhs[i] - upper[i] * phi[i + 1]) / diagonal[i];
    }
    return phi;
}

std::vector<double> calculate_velocity(const std::vector<double>& phi, double h) {
    const int n = static_cast<int>(phi.size());
    std::vector<double> u(n);
    const double two_h = 2.0 * h;

    // На концах используем односторонние формулы второго порядка.
    u.front() = (-3.0 * phi[0] + 4.0 * phi[1] - phi[2]) / two_h;
    u.back() = (3.0 * phi[n - 1] - 4.0 * phi[n - 2] + phi[n - 3]) / two_h;
    for (int i = 1; i < n - 1; ++i) {
        u[i] = (phi[i + 1] - phi[i - 1]) / two_h;
    }
    return u;
}

int main() {
    const std::vector<int> grid_sizes = {10, 20, 40, 80, 160};
    const int profile_n = 40;

    if (grid_sizes.size() < 2 || grid_sizes.front() < 3 ||
        std::adjacent_find(grid_sizes.begin(), grid_sizes.end(),
                           [](int a, int b) { return a >= b; }) != grid_sizes.end() ||
        std::find(grid_sizes.begin(), grid_sizes.end(), profile_n) == grid_sizes.end()) {
        std::cerr << "Use at least two increasing grid sizes (N >= 3). "
                     "Include profile_n in grid_sizes.\n";
        return 1;
    }

    std::filesystem::create_directories("data");
    std::ofstream profiles("data/profiles.csv");
    std::ofstream errors("data/errors.csv");
    if (!profiles || !errors) {
        std::cerr << "Could not open CSV files in data/.\n";
        return 1;
    }
    profiles << std::setprecision(16) << "N,R,phi_num,phi_exact,u_num,u_exact\n";
    errors << std::setprecision(16) << "N,h,error_phi,error_u\n";

    for (const int n : grid_sizes) {
        const double h = (right - left) / (n - 1);
        std::vector<double> r(n);
        for (int i = 0; i < n; ++i) {
            r[i] = left + i * h;
        }

        const auto phi = solve_potential(r, h);
        const auto u = calculate_velocity(phi, h);
        double error_phi = 0.0;
        double error_u = 0.0;

        for (int i = 0; i < n; ++i) {
            const double phi_ref = exact_phi(r[i]);
            const double u_ref = exact_u(r[i]);
            error_phi = std::max(error_phi, std::abs(phi[i] - phi_ref));
            error_u = std::max(error_u, std::abs(u[i] - u_ref));

            if (n == profile_n) {
                profiles << n << ',' << r[i] << ',' << phi[i] << ',' << phi_ref
                         << ',' << u[i] << ',' << u_ref << '\n';
            }
        }

        errors << n << ',' << h << ',' << error_phi << ',' << error_u << '\n';
        std::cout << "N = " << n << ", E_phi = " << error_phi
                  << ", E_u = " << error_u << '\n';
    }

    profiles.close();
    errors.close();
    if (!profiles || !errors) {
        std::cerr << "Could not finish writing the CSV files.\n";
        return 1;
    }
}
