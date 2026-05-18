from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SECRET_KEY'] = 'dev-secret-key'
db = SQLAlchemy(app)


ASSET_TYPES = ['Laptop', 'Monitor', 'Phone', 'Software License']
DEPARTMENTS = ['IT', 'HR', 'Finance', 'Marketing', 'Engineering', 'Operations', 'Sales']


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    assets = db.relationship('Asset', backref='employee', lazy=True)


class Asset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    asset_type = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(100), nullable=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=True)


# --- Dashboard ---

@app.route('/')
def index():
    total_employees = Employee.query.count()
    total_assets = Asset.query.count()
    assigned = Asset.query.filter(Asset.employee_id.isnot(None)).count()
    unassigned = total_assets - assigned
    asset_counts = {t: Asset.query.filter_by(asset_type=t).count() for t in ASSET_TYPES}
    return render_template('index.html',
                           total_employees=total_employees,
                           total_assets=total_assets,
                           assigned=assigned,
                           unassigned=unassigned,
                           asset_counts=asset_counts)


# --- Employees ---

@app.route('/employees')
def employees():
    all_employees = Employee.query.order_by(Employee.name).all()
    return render_template('employees.html', employees=all_employees)


@app.route('/employees/add', methods=['GET', 'POST'])
def add_employee():
    if request.method == 'POST':
        name = request.form['name'].strip()
        department = request.form['department'].strip()
        location = request.form['location'].strip()
        if not name or not department or not location:
            flash('All fields are required.', 'danger')
        else:
            db.session.add(Employee(name=name, department=department, location=location))
            db.session.commit()
            flash(f'Employee "{name}" added.', 'success')
            return redirect(url_for('employees'))
    return render_template('add_employee.html', departments=DEPARTMENTS, action='Add', employee=None)


@app.route('/employees/<int:employee_id>')
def employee_detail(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    return render_template('employee_detail.html', employee=employee)


@app.route('/employees/<int:employee_id>/edit', methods=['GET', 'POST'])
def edit_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    if request.method == 'POST':
        employee.name = request.form['name'].strip()
        employee.department = request.form['department'].strip()
        employee.location = request.form['location'].strip()
        if not employee.name or not employee.department or not employee.location:
            flash('All fields are required.', 'danger')
        else:
            db.session.commit()
            flash('Employee updated.', 'success')
            return redirect(url_for('employee_detail', employee_id=employee.id))
    return render_template('add_employee.html', departments=DEPARTMENTS, action='Edit', employee=employee)


@app.route('/employees/<int:employee_id>/delete', methods=['POST'])
def delete_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    for asset in employee.assets:
        asset.employee_id = None
    db.session.delete(employee)
    db.session.commit()
    flash(f'Employee "{employee.name}" deleted. Their assets are now unassigned.', 'warning')
    return redirect(url_for('employees'))


# --- Assets ---

@app.route('/assets')
def assets():
    query = Asset.query
    filter_param = request.args.get('filter')
    type_param = request.args.get('type')

    if filter_param == 'assigned':
        query = query.filter(Asset.employee_id.isnot(None))
    elif filter_param == 'unassigned':
        query = query.filter(Asset.employee_id.is_(None))

    if type_param:
        query = query.filter_by(asset_type=type_param)

    all_assets = query.order_by(Asset.asset_type, Asset.name).all()

    title = 'Assets'
    if filter_param == 'assigned':
        title = 'Assigned Assets'
    elif filter_param == 'unassigned':
        title = 'Unassigned Assets'
    elif type_param:
        title = f'{type_param}s'

    return render_template('assets.html', assets=all_assets, title=title,
                           active_filter=filter_param, active_type=type_param)


@app.route('/assets/add', methods=['GET', 'POST'])
def add_asset():
    employees = Employee.query.order_by(Employee.name).all()
    if request.method == 'POST':
        asset_type = request.form['asset_type']
        name = request.form['name'].strip()
        serial_number = request.form.get('serial_number', '').strip() or None
        employee_id = request.form.get('employee_id') or None
        if not asset_type or not name:
            flash('Asset type and name are required.', 'danger')
        else:
            db.session.add(Asset(asset_type=asset_type, name=name,
                                 serial_number=serial_number, employee_id=employee_id))
            db.session.commit()
            flash(f'Asset "{name}" added.', 'success')
            return redirect(url_for('assets'))
    return render_template('add_asset.html', asset_types=ASSET_TYPES,
                           employees=employees, action='Add', asset=None)


@app.route('/assets/<int:asset_id>/edit', methods=['GET', 'POST'])
def edit_asset(asset_id):
    asset = db.get_or_404(Asset, asset_id)
    employees = Employee.query.order_by(Employee.name).all()
    if request.method == 'POST':
        asset.asset_type = request.form['asset_type']
        asset.name = request.form['name'].strip()
        asset.serial_number = request.form.get('serial_number', '').strip() or None
        asset.employee_id = request.form.get('employee_id') or None
        if not asset.asset_type or not asset.name:
            flash('Asset type and name are required.', 'danger')
        else:
            db.session.commit()
            flash('Asset updated.', 'success')
            return redirect(url_for('assets'))
    return render_template('add_asset.html', asset_types=ASSET_TYPES,
                           employees=employees, action='Edit', asset=asset)


@app.route('/assets/<int:asset_id>/delete', methods=['POST'])
def delete_asset(asset_id):
    asset = db.get_or_404(Asset, asset_id)
    db.session.delete(asset)
    db.session.commit()
    flash(f'Asset "{asset.name}" deleted.', 'warning')
    return redirect(url_for('assets'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
