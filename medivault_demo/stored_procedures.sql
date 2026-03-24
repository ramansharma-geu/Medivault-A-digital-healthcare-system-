-- Example MySQL trigger to notify pharmacy when stock drops below threshold
DELIMITER //
CREATE TRIGGER after_medicine_update
AFTER UPDATE ON Medicine
FOR EACH ROW
BEGIN
  IF NEW.stock_qty < NEW.threshold_qty THEN
    INSERT INTO Reminder (patient_id, medicine_id, reminder_time, reminder_date, status)
    VALUES (NULL, NEW.medicine_id, 'Morning', CURDATE(), 'Pending');
    -- Note: In real setup, notification table or message queue preferred.
  END IF;
END;//
DELIMITER ;
