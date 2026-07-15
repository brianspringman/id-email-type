This project will be a python script to be run locally to classify emails as 'business' or 'personal'.
Requirements
    Classification is based on the email domain.
    Personal emails are those with domains of public email services like gmail or yahoo
    Business emails are those with business-specific domains
    The type will be stored in a column title "email_type" with the values of either "business" or "personal"
    The script will handle either csv or xslx file formats.
    If there are two emails in a record, the record will be split into two rows with one email per record and repeating the name field.
    The new "email_type" column will be added to the end of the sheet regardless of the number of columns
    The title of the email column may vary so a fuzzy match will be used to determine the column most likely to contain the emails, both from the title and content (i.e. has an email address '@domain')
    