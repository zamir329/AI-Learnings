# TypeScript & NestJS Coding Standards

## TypeScript Basics
- Strict mode must be enabled: `"strict": true` in tsconfig
- No `any` type — use `unknown` if type is truly unknown, then narrow
- All function parameters and return types must be explicitly typed
- Use `interface` for object shapes, `type` for unions/intersections
- Use `readonly` for properties that should not be mutated
- Use `const` over `let`; never use `var`
- Prefer optional chaining `?.` and nullish coalescing `??` over manual null checks

## NestJS Conventions
- One module per feature domain (e.g. `auth/`, `users/`, `projects/`)
- Each module must have: controller, service, module file
- DTOs must use `class-validator` decorators (`@IsString()`, `@IsEmail()`, etc.)
- All DTO properties must have `@ApiProperty()` for Swagger docs
- Services handle business logic only — no HTTP concerns
- Controllers handle routing and request/response mapping only — no business logic
- Use `@Injectable()` on all services
- Use constructor injection — never instantiate services directly

## Error Handling
- Use NestJS built-in exceptions: `NotFoundException`, `UnauthorizedException`, `BadRequestException`
- Never throw raw `Error` objects from controllers or services
- Use global exception filter to standardize error responses
- Log all unhandled errors with context (userId, endpoint, request body shape)

## Security
- All endpoints must be protected by `JwtAuthGuard` unless explicitly marked `@Public()`
- Never return password hashes or sensitive fields in API responses
- Use `@CurrentUser()` decorator — never trust userId from request body
- Validate all DTOs at controller level with `ValidationPipe`
- Environment variables must be accessed via `ConfigService` — never `process.env` directly
- JWT secrets and API keys must come from env — never hardcode
- Use `@Roles()` guard for authorization — never do role checks in service methods

## Database (Prisma)
- Use Prisma ORM — no raw SQL
- All DB operations must be in the service layer — never in controllers
- Use transactions (`prisma.$transaction`) for multi-step writes
- Never `select: *` — always specify required fields explicitly
- Pagination is required on all list endpoints — never return unbounded results

## API Design
- RESTful naming: `GET /users`, `POST /users`, `GET /users/:id`, `PATCH /users/:id`
- Use `PATCH` for partial updates, `PUT` for full replacement
- All responses must be typed DTOs or Swagger-documented interfaces
- Use HTTP status codes correctly: 201 for creation, 204 for no-content deletes
- Validate path params with `ParseUUIDPipe` or `ParseIntPipe`

## Testing
- Unit tests for all service methods
- Integration tests for all controller endpoints
- Test file co-located: `auth.service.spec.ts` next to `auth.service.ts`
- Mock external dependencies (Prisma, external APIs) in unit tests
- Use real DB in integration tests

## General
- Max function length: 40 lines
- No nested ternaries
- No commented-out code in production
- Use `async/await` — avoid raw `.then()` chains
- Export barrel files (`index.ts`) for each module's public API
