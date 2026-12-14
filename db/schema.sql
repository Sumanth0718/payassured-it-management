CREATE TABLE employees (
 id serial PRIMARY KEY, employee_id text UNIQUE NOT NULL, employee_name text NOT NULL, email text NOT NULL, department text NOT NULL,
 employment_status text NOT NULL DEFAULT 'Active' CHECK(employment_status IN ('Active','Inactive')),
 created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now());
CREATE UNIQUE INDEX employee_email ON employees(lower(email));
CREATE TABLE assets (
 id serial PRIMARY KEY, asset_code text UNIQUE NOT NULL, asset_name text NOT NULL, asset_category text NOT NULL CHECK(asset_category IN ('Laptop','Desktop','Mobile Phone','Monitor','Networking Equipment','Accessories','Other')), brand text NOT NULL, model text NOT NULL, serial_number text NOT NULL,
 purchase_date date NOT NULL, purchase_price numeric(16,2) NOT NULL CHECK(purchase_price>0), warranty_expiry_date date NOT NULL CHECK(warranty_expiry_date>=purchase_date),
 asset_status text NOT NULL DEFAULT 'Available' CHECK(asset_status IN ('Available','Assigned','Under Maintenance','Retired')), assigned_employee_id int REFERENCES employees, notes text DEFAULT '',
 created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now(), CHECK((asset_status='Assigned')=(assigned_employee_id IS NOT NULL)));
CREATE TABLE subscriptions (
 id serial PRIMARY KEY, subscription_name text NOT NULL, service_provider text NOT NULL, subscription_category text NOT NULL CHECK(subscription_category IN ('Productivity Software','Cloud Infrastructure','Artificial Intelligence','Developer Tools','Security','Domain and Hosting','Communication','Other')), subscription_cost numeric(16,2) NOT NULL CHECK(subscription_cost>0),
 billing_cycle text NOT NULL CHECK(billing_cycle IN ('Monthly','Quarterly','Half-Yearly','Yearly')), subscription_start_date date NOT NULL, next_renewal_date date NOT NULL CHECK(next_renewal_date>=subscription_start_date),
 total_licenses int NOT NULL CHECK(total_licenses>0), used_licenses int NOT NULL CHECK(used_licenses BETWEEN 0 AND total_licenses), subscription_status text NOT NULL DEFAULT 'Active' CHECK(subscription_status IN ('Active','Cancelled','Expired')), auto_renewal boolean NOT NULL DEFAULT false, notes text DEFAULT '',
 created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now());
CREATE INDEX asset_owner ON assets(assigned_employee_id);
CREATE INDEX asset_filter ON assets(asset_status,asset_category);
CREATE INDEX renewal_filter ON subscriptions(subscription_status,next_renewal_date);
CREATE INDEX employee_department ON employees(department);
